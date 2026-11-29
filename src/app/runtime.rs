use super::{AppError, AppStage};

use std::{any::Any, panic::{catch_unwind, resume_unwind, AssertUnwindSafe}};
use std::sync::{
    Mutex, MutexGuard, OnceLock,
    atomic::{AtomicBool, AtomicU32, Ordering},
};

#[cfg(target_os = "windows")]
use winit::platform::windows::WindowAttributesExtWindows;

use winit::{
    application::ApplicationHandler,
    event::{DeviceEvent, DeviceId, WindowEvent},
    event_loop::{ActiveEventLoop, EventLoop, EventLoopProxy},
    window::{CursorGrabMode, Fullscreen, Icon, WindowAttributes, WindowId},
};

use std::time::{Duration, Instant};

use crate::graphics::{Graphics, Texture};
use crate::input::{
    advance_keyboard_frame, advance_mouse_frame, clear_mouse_motion, release_input, reset_input, handle_cursor_moved, handle_keyboard_input,
    handle_mouse_input, handle_mouse_motion, handle_mouse_wheel,
};
use crate::platform::window::PlatformWindow;

/// Initial window title and logical-pixel client size; defaults to Oxide at 1280 by 720.
#[derive(Debug, Clone)]
pub struct AppConfig {
    /// Initial window title; defaults to Oxide.
    pub title: String,
    /// Initial client width in logical pixels; must be positive.
    pub width: u32,
    /// Initial client height in logical pixels; must be positive.
    pub height: u32,
}

impl Default for AppConfig {
    fn default() -> Self {
        Self {
            title: String::from("Oxide"),
            width: 1280,
            height: 720,
        }
    }
}

/// Application lifecycle implemented by initialize, update, and draw callbacks.
pub trait Game {
    /// Called once after the window and graphics are ready; load persistent resources here.
    fn initialize(&mut self) {}
    /// Updates game logic and input for a drawable frame. Paused while minimized, occluded, or suspended; focus loss alone does not pause it.
    fn update(&mut self, _time: &GameTime) {}
    /// Called each frame to bind cameras, set lighting, and submit draw calls.
    fn draw(&mut self, _graphics: &mut Graphics) {}
}

/// Timing information for the current frame.
#[repr(C)]
#[derive(Debug, Clone, Copy)]
pub struct GameTime {
    delta_seconds: f64,
    total_seconds: f64,
}

impl GameTime {
    pub(crate) const ABI_FIELD_OFFSETS: &'static [u32] = &[std::mem::offset_of!(Self, delta_seconds) as u32, std::mem::offset_of!(Self, total_seconds) as u32];
    /// Active simulation step in seconds, capped at 0.1; zero on the first update after a pause.
    pub fn delta_seconds(&self) -> f64 {
        self.delta_seconds
    }

    /// Sum of delivered simulation steps; excludes initialization, paused time, and capped stall excess.
    pub fn total_seconds(&self) -> f64 {
        self.total_seconds
    }
}

#[derive(Debug)]
enum AppCommand {
    SetTitle(String),
    SetIcon {
        width: u32,
        height: u32,
        rgba: Vec<u8>,
    },
    SetBackbufferSize(u32, u32),
    SetFullscreen(bool),
    SetCursorVisible(bool),
    SetCursorGrabbed(bool),
}

static RUNNING: AtomicBool = AtomicBool::new(false);
static EXIT_REQUESTED: AtomicBool = AtomicBool::new(false);

static WAKE: Mutex<Option<EventLoopProxy<()>>> = Mutex::new(None);

static COMMANDS: OnceLock<Mutex<Vec<AppCommand>>> = OnceLock::new();
static WINDOW_WIDTH: AtomicU32 = AtomicU32::new(0);
static WINDOW_HEIGHT: AtomicU32 = AtomicU32::new(0);
static WINDOW_FOCUSED: AtomicBool = AtomicBool::new(false);
static WINDOW_FULLSCREEN: AtomicBool = AtomicBool::new(false);

fn commands() -> MutexGuard<'static, Vec<AppCommand>> {
    COMMANDS
        .get_or_init(|| Mutex::new(Vec::new()))
        .lock()
        .unwrap_or_else(|poisoned| poisoned.into_inner())
}

fn push_command(command: AppCommand) {
    commands().push(command);
    wake_event_loop();
}

fn wake_event_loop() {
    if let Some(proxy) = WAKE.lock().unwrap_or_else(|p| p.into_inner()).as_ref() {
        let _ = proxy.send_event(());
    }
}

/// Requests that the running Oxide application exit.
pub fn exit() {
    EXIT_REQUESTED.store(true, Ordering::Release);
    wake_event_loop();
}

/// Changes the window title.
pub fn set_window_name(name: impl Into<String>) {
    push_command(AppCommand::SetTitle(name.into()));
}

/// Changes the window icon using the RGBA pixels of a texture.
pub fn set_window_logo(texture: &Texture) {
    push_command(AppCommand::SetIcon {
        width: texture.width(),
        height: texture.height(),
        rgba: texture.pixels().to_vec(),
    });
}

/// Requests a new window/backbuffer size.
pub fn set_preferred_backbuffer_size(width: u32, height: u32) {
    if width == 0 || height == 0 {
        return;
    }

    push_command(AppCommand::SetBackbufferSize(width, height));
}

/// Returns the current client width in physical pixels.
pub fn window_width() -> u32 {
    WINDOW_WIDTH.load(Ordering::Relaxed)
}

/// Returns the current client height in physical pixels.
pub fn window_height() -> u32 {
    WINDOW_HEIGHT.load(Ordering::Relaxed)
}

/// Returns whether the application window currently has focus.
pub fn is_window_focused() -> bool {
    WINDOW_FOCUSED.load(Ordering::Relaxed)
}

/// Enables or disables borderless fullscreen on the current monitor.
pub fn set_fullscreen(fullscreen: bool) {
    push_command(AppCommand::SetFullscreen(fullscreen));
}

/// Returns whether Oxide has requested fullscreen mode.
pub fn is_fullscreen() -> bool {
    WINDOW_FULLSCREEN.load(Ordering::Relaxed)
}

/// Shows or hides the OS cursor over the game window.
pub fn set_cursor_visible(visible: bool) {
    push_command(AppCommand::SetCursorVisible(visible));
}

/// Grabs/releases the cursor for mouse-look style controls.
pub fn set_cursor_grabbed(grabbed: bool) {
    push_command(AppCommand::SetCursorGrabbed(grabbed));
}

// Owns global per-run state, including cleanup after errors or callback panics.
struct RunSession;
impl RunSession {
    fn acquire() -> Result<Self, AppError> {
        RUNNING.compare_exchange(false, true, Ordering::AcqRel, Ordering::Acquire)
            .map_err(|_| AppError::new(AppStage::AlreadyRunning,
                std::io::Error::other("nested and concurrent runs are unsupported")))?;
        reset_window_state();
        Ok(Self)
    }
}
impl Drop for RunSession {
    fn drop(&mut self) {
        reset_window_state();
        RUNNING.store(false, Ordering::Release);
    }
}
fn reset_window_state() {
    commands().clear();
    *WAKE.lock().unwrap_or_else(|p| p.into_inner()) = None;
    EXIT_REQUESTED.store(false, Ordering::Release);
    WINDOW_WIDTH.store(0, Ordering::Relaxed);
    WINDOW_HEIGHT.store(0, Ordering::Relaxed);
    WINDOW_FOCUSED.store(false, Ordering::Relaxed);
    WINDOW_FULLSCREEN.store(false, Ordering::Relaxed);
    reset_input();
}

#[derive(Default)]
struct Lifecycle {
    error: Option<AppError>,
    panic: Option<Box<dyn Any + Send>>,
    stopped: bool,
}
impl Lifecycle {
    fn should_stop(&mut self) -> bool {
        self.stopped |= EXIT_REQUESTED.load(Ordering::Acquire);
        self.stopped
    }
    fn fail(&mut self, error: AppError) {
        if self.error.is_none() { self.error = Some(error); }
        self.stopped = true;
    }
    fn callback(&mut self, callback: impl FnOnce()) {
        if self.should_stop() { return; }
        if let Err(payload) = catch_unwind(AssertUnwindSafe(callback)) {
            self.panic = Some(payload);
            self.stopped = true;
        }
        self.should_stop();
    }
    fn graphics(&mut self, stage: AppStage, result: crate::graphics::GraphicsResult<()>) {
        if let Err(error) = result { self.fail(AppError::new(stage, error)); }
    }
    fn finish(self) -> Result<(), AppError> {
        if let Some(payload) = self.panic { resume_unwind(payload); }
        self.error.map_or(Ok(()), Err)
    }
}

// The simulation clock advances only when an update is delivered. Resetting its
// anchor on suspension excludes paused time; bounding stalls avoids catch-up jumps.
#[derive(Default)]
struct FrameClock {
    last: Option<Instant>,
    total: Duration,
}
impl FrameClock {
    fn pause(&mut self) { self.last = None; }
    fn tick(&mut self, now: Instant) -> GameTime {
        let delta = self.last.replace(now)
            .map(|last| now.saturating_duration_since(last).min(Duration::from_millis(100)))
            .unwrap_or_default();
        self.total += delta;
        GameTime { delta_seconds: delta.as_secs_f64(), total_seconds: self.total.as_secs_f64() }
    }
}

#[derive(Default)]
struct FrameState {
    width: u32,
    height: u32,
    focused: bool,
    minimized: bool,
    occluded: bool,
    suspended: bool,
    clock: FrameClock,
}
impl FrameState {
    fn active(&self) -> bool {
        self.width > 0 && self.height > 0 && !self.minimized && !self.occluded && !self.suspended
    }
    fn accepts_input(&self) -> bool { self.focused && self.active() }
    fn complete_frame(&self) {
        if self.active() {
            advance_keyboard_frame();
            advance_mouse_frame();
        }
    }
    fn activity_changed(&mut self, was_active: bool) {
        if was_active != self.active() { self.clock.pause(); }
        if was_active && !self.active() { release_input(); }
    }
    fn size(&mut self, width: u32, height: u32) {
        let active = self.active();
        if (self.width, self.height) != (width, height) { self.clock.pause(); }
        self.width = width; self.height = height;
        self.activity_changed(active);
    }
    fn minimized(&mut self, minimized: bool) {
        let active = self.active();self.minimized = minimized;self.activity_changed(active);
    }
    fn occluded(&mut self, occluded: bool) {
        let active = self.active();self.occluded = occluded;self.activity_changed(active);
    }
    fn suspended(&mut self, suspended: bool) {
        let active = self.active();self.suspended = suspended;self.activity_changed(active);
    }
    fn focus(&mut self, focused: bool) {
        if self.focused != focused { clear_mouse_motion(); }
        if !focused { release_input(); }
        self.focused = focused;
    }
    fn keyboard(&self, key: winit::keyboard::PhysicalKey, state: winit::event::ElementState, synthetic: bool, repeat: bool) {
        // Focus is tracked explicitly, so OS-synthesized presses cannot revive
        // held movement keys. Repeat events add nothing to physical-key polling.
        if self.accepts_input() && !synthetic && !repeat { handle_keyboard_input(key, state); }
    }
    fn mouse_button(&self, button: winit::event::MouseButton, state: winit::event::ElementState) {
        if self.accepts_input() { handle_mouse_input(button, state); }
    }
    fn mouse_motion(&self, delta: (f64, f64)) {
        if self.accepts_input() { handle_mouse_motion(delta); }
    }
    fn cursor_moved(&self, position: winit::dpi::PhysicalPosition<f64>) {
        if self.accepts_input() { handle_cursor_moved(position); }
    }
    fn mouse_wheel(&self, delta: winit::event::MouseScrollDelta) {
        if self.accepts_input() { handle_mouse_wheel(delta); }
    }
}

struct CursorPolicy {
    grabbed: bool,
    visible: bool,
    attempted: Option<(bool, bool)>,
}
impl Default for CursorPolicy {
    fn default() -> Self { Self { grabbed: false, visible: true, attempted: None } }
}
impl CursorPolicy {
    fn desired(&self, interactive: bool) -> (bool, bool) {
        (interactive && self.grabbed, !interactive || self.visible)
    }
}

struct App<G: Game> {
    game: G,
    lifecycle: Lifecycle,
    config: AppConfig,
    window: Option<PlatformWindow>,
    graphics: Option<Graphics>,
    frame: FrameState,
    cursor: CursorPolicy,
}

impl<G: Game> App<G> {
    fn run_frame(&mut self, event_loop: &ActiveEventLoop) {
        if self.stop_if_requested(event_loop) { return; }
        self.apply_commands(event_loop);
        if self.stop_if_requested(event_loop) || !self.prepare_frame(event_loop) { return; }
        let time = self.frame.clock.tick(Instant::now());

        self.lifecycle.callback(|| self.game.update(&time));
        if self.stop_if_requested(event_loop) { return; }
        self.apply_commands(event_loop);
        if self.stop_if_requested(event_loop) { return; }

        if !self.prepare_frame(event_loop) { return; }
        if let Some(graphics) = &mut self.graphics {
            self.lifecycle.graphics(AppStage::BeginFrame, graphics.begin_frame());
        }
        if self.stop_if_requested(event_loop) { return; }
        if let Some(graphics) = &mut self.graphics {
            self.lifecycle.callback(|| self.game.draw(graphics));
        }
        if self.stop_if_requested(event_loop) { return; }
        if let Some(graphics) = &mut self.graphics {
            self.lifecycle.graphics(AppStage::EndFrame, graphics.end_frame());
        }
        if self.stop_if_requested(event_loop) { return; }
        // Apply resizing only after submitting the frame, never inside an open list.
        self.apply_commands(event_loop);
        if self.stop_if_requested(event_loop) { return; }

        self.frame.complete_frame();
        self.request_redraw();
    }

    // Size events only update state. Allocate GPU resources just before the next
    // active frame, coalescing resize storms and never resizing an open list.
    fn resize(&mut self, width: u32, height: u32) {
        if self.cursor.grabbed && (self.frame.width, self.frame.height) != (width, height) {
            // Confinement uses screen coordinates; refresh it for the new bounds.
            self.cursor.attempted = None;
            clear_mouse_motion();
        }
        self.frame.size(width, height);
        WINDOW_WIDTH.store(width, Ordering::Relaxed);
        WINDOW_HEIGHT.store(height, Ordering::Relaxed);
    }

    fn refresh_window_state(&mut self) {
        if let Some(window) = &self.window {
            let size = window.inner().inner_size();
            let minimized = window.inner().is_minimized().unwrap_or(false);
            self.resize(size.width, size.height);
            self.frame.minimized(minimized);
        }
        self.sync_cursor();
    }

    fn prepare_frame(&mut self, event_loop: &ActiveEventLoop) -> bool {
        self.refresh_window_state();
        if !self.frame.active() { return false; }
        if let Some(graphics) = &mut self.graphics {
            self.lifecycle.graphics(AppStage::Resize, graphics.resize(self.frame.width, self.frame.height));
        }
        !self.stop_if_requested(event_loop)
    }

    fn request_redraw(&self) {
        if self.frame.active() {
            if let Some(window) = &self.window { window.inner().request_redraw(); }
        }
    }

    fn sync_cursor(&mut self) {
        let desired = self.cursor.desired(self.frame.accepts_input());
        if self.cursor.attempted == Some(desired) { return; }
        if let Some(window) = &self.window {
            let result = if desired.0 {
                window.inner().set_cursor_grab(CursorGrabMode::Locked)
                    .or_else(|_| window.inner().set_cursor_grab(CursorGrabMode::Confined))
            } else { window.inner().set_cursor_grab(CursorGrabMode::None) };
            // Preserve the requested mode for focus/restore retries. If capture
            // fails, keep the OS cursor visible so the user cannot lose it.
            let visible = desired.1 || (desired.0 && result.is_err());
            window.inner().set_cursor_visible(visible);
            self.cursor.attempted = Some(desired);
        }
    }

    fn release_cursor(&mut self) {
        if let Some(window) = &self.window {
            let _ = window.inner().set_cursor_grab(CursorGrabMode::None);
            window.inner().set_cursor_visible(true);
        }
        self.cursor.attempted = None;
    }

    fn stop_if_requested(&mut self, event_loop: &ActiveEventLoop) -> bool {
        if self.lifecycle.should_stop() { event_loop.exit(); true } else { false }
    }

    fn apply_commands(&mut self, event_loop: &ActiveEventLoop) {
        if self.stop_if_requested(event_loop) { return; }
        let pending = {
            let mut queue = commands();
            std::mem::take(&mut *queue)
        };

        for command in pending {
            if self.stop_if_requested(event_loop) { break; }
            match command {

                AppCommand::SetTitle(title) => {
                    if let Some(window) = &self.window {
                        window.inner().set_title(&title);
                    }
                }

                AppCommand::SetIcon {
                    width,
                    height,
                    rgba,
                } => {
                    if let Some(window) = &self.window {
                        if let Ok(icon) = Icon::from_rgba(rgba, width, height) {
                            window.inner().set_window_icon(Some(icon));
                        }
                    }
                }

                AppCommand::SetBackbufferSize(width, height) => {
                    if let Some(window) = &self.window {
                        if let Some(size) = window.inner().request_inner_size(winit::dpi::PhysicalSize::new(width, height)) {
                            self.resize(size.width, size.height);
                        }
                    }
                }

                AppCommand::SetFullscreen(fullscreen) => {
                    if let Some(window) = &self.window {
                        let mode = if fullscreen {
                            Some(Fullscreen::Borderless(None))
                        } else {
                            None
                        };

                        window.inner().set_fullscreen(mode);
                        WINDOW_FULLSCREEN.store(fullscreen, Ordering::Relaxed);
                    }
                }

                AppCommand::SetCursorVisible(visible) => {
                    self.cursor.visible = visible;
                    self.sync_cursor();
                }

                AppCommand::SetCursorGrabbed(grabbed) => {
                    self.cursor.grabbed = grabbed;
                    self.cursor.attempted = None;
                    clear_mouse_motion();
                    self.sync_cursor();
                }
            }
        }
    }
}

impl<G: Game> ApplicationHandler for App<G> {
    fn user_event(&mut self, event_loop: &ActiveEventLoop, _event: ()) {
        if self.stop_if_requested(event_loop) { return; }
        // Commands and exit remain live even when no redraw is scheduled.
        self.apply_commands(event_loop);
        if self.stop_if_requested(event_loop) { return; }
        self.refresh_window_state();
        self.request_redraw();
    }

    fn exiting(&mut self, _event_loop: &ActiveEventLoop) {
        self.lifecycle.stopped = true;
        self.release_cursor();
        release_input();
        drop(self.graphics.take());
        drop(self.window.take());
    }

    fn resumed(&mut self, event_loop: &ActiveEventLoop) {
        if self.stop_if_requested(event_loop) { return; }
        self.frame.suspended(false);
        if self.window.is_some() {
            if let Some(window) = &self.window { self.frame.focus(window.inner().has_focus()); }
            WINDOW_FOCUSED.store(self.frame.focused, Ordering::Relaxed);
            self.refresh_window_state();self.request_redraw();return;
        }

        let attributes = WindowAttributes::default()
            .with_title(&self.config.title)
            .with_inner_size(winit::dpi::LogicalSize::new(
                self.config.width,
                self.config.height,
            ));

        #[cfg(target_os = "windows")]
        let attributes = attributes.with_drag_and_drop(false);

        let window = match event_loop.create_window(attributes) {
            Ok(window) => window,
            Err(error) => { self.lifecycle.fail(AppError::new(AppStage::Window, error)); self.stop_if_requested(event_loop); return; }
        };
        let platform_window = PlatformWindow::new(window);
        let graphics = match Graphics::new(&platform_window) {
            Ok(graphics) => graphics,
            Err(error) => { self.lifecycle.fail(AppError::new(AppStage::GraphicsInitialization, error)); self.stop_if_requested(event_loop); return; }
        };

        let size = platform_window.inner().inner_size();
        WINDOW_WIDTH.store(size.width, Ordering::Relaxed);
        WINDOW_HEIGHT.store(size.height, Ordering::Relaxed);
        self.frame.size(size.width, size.height);
        self.frame.focus(platform_window.inner().has_focus());
        WINDOW_FOCUSED.store(self.frame.focused, Ordering::Relaxed);

        self.window = Some(platform_window);
        self.graphics = Some(graphics);

        self.lifecycle.callback(|| self.game.initialize());
        if self.stop_if_requested(event_loop) { return; }
        self.apply_commands(event_loop);
        if self.stop_if_requested(event_loop) { return; }

        self.refresh_window_state();
        self.request_redraw();
    }

    fn suspended(&mut self, _event_loop: &ActiveEventLoop) {
        self.frame.suspended(true);
        WINDOW_FOCUSED.store(false, Ordering::Relaxed);
        self.sync_cursor();
    }

    fn device_event(
        &mut self,
        _event_loop: &ActiveEventLoop,
        _device_id: DeviceId,
        event: DeviceEvent,
    ) {
        if let DeviceEvent::MouseMotion { delta } = event {
            self.frame.mouse_motion(delta);
        }
    }

    fn window_event(
        &mut self,
        event_loop: &ActiveEventLoop,
        window_id: WindowId,
        event: WindowEvent,
    ) {
        if self.stop_if_requested(event_loop) { return; }
        if self.window.as_ref().is_none_or(|window| window.inner().id() != window_id) { return; }
        match event {
            WindowEvent::CloseRequested => { self.lifecycle.stopped = true; event_loop.exit(); },

            WindowEvent::RedrawRequested => {
                self.run_frame(event_loop);
            }

            WindowEvent::Resized(size) => {
                self.resize(size.width, size.height);
                if let Some(window) = &self.window { self.frame.minimized(window.inner().is_minimized().unwrap_or(false)); }
                self.sync_cursor();self.request_redraw();
            }

            WindowEvent::Moved(_) => {
                if self.cursor.grabbed {
                    self.cursor.attempted = None;
                    clear_mouse_motion();
                    self.sync_cursor();
                }
            }

            WindowEvent::Occluded(occluded) => {
                self.frame.occluded(occluded);self.sync_cursor();self.request_redraw();
            }

            WindowEvent::Focused(focused) => {
                self.frame.focus(focused);
                WINDOW_FOCUSED.store(focused && !self.frame.suspended, Ordering::Relaxed);
                self.sync_cursor();self.request_redraw();
            }

            WindowEvent::KeyboardInput { event, is_synthetic, .. } => {
                self.frame.keyboard(event.physical_key, event.state, is_synthetic, event.repeat);
            }

            WindowEvent::MouseInput { state, button, .. } => {
                self.frame.mouse_button(button, state);
            }

            WindowEvent::CursorMoved { position, .. } => {
                self.frame.cursor_moved(position);
            }

            WindowEvent::MouseWheel { delta, .. } => {
                self.frame.mouse_wheel(delta);
            }

            _ => {}
        }
    }
}

/// Runs the blocking window event loop on the calling thread.
///
/// Calls initialize once, then update followed by draw each frame. Engine failures
/// return an AppError with the operation and original cause. Exit requests stop
/// before the next callback or frame submission. Rust callback panics are resumed
/// only after leaving the platform loop and dropping graphics/window resources.
/// Run on the platform's main event-loop thread. Winit permits one event loop per
/// process; nested/concurrent runs return an error. Zero dimensions are invalid.
pub fn run<G: Game>(game: G, config: AppConfig) -> Result<(), AppError> {
    validate_config(&config)?;
    let session = RunSession::acquire()?;
    // Some platform thread/lifetime checks panic instead of returning EventLoopError.
    let event_loop = catch_unwind(EventLoop::new).map_err(|payload| {
        let message = payload.downcast_ref::<&str>().map(|s| s.to_string())
            .or_else(|| payload.downcast_ref::<String>().cloned())
            .unwrap_or_else(|| "event loop creation panicked".into());
        AppError::new(AppStage::EventLoop, std::io::Error::other(message))
    })?.map_err(|error| AppError::new(AppStage::EventLoop, error))?;
    *WAKE.lock().unwrap_or_else(|p| p.into_inner()) = Some(event_loop.create_proxy());
    let mut app = App {
        game, lifecycle: Lifecycle::default(), config, window: None, graphics: None,
        frame: FrameState::default(), cursor: CursorPolicy::default(),
    };
    if let Err(error) = event_loop.run_app(&mut app) {
        app.lifecycle.fail(AppError::new(AppStage::EventLoop, error));
    }
    // Make teardown precede returning errors or resuming a user panic.
    let lifecycle = std::mem::take(&mut app.lifecycle);
    app.release_cursor();
    drop(app.graphics.take());
    drop(app.window.take());
    drop(app);
    drop(session);
    lifecycle.finish()
}

fn validate_config(config: &AppConfig) -> Result<(), AppError> {
    if config.width == 0 || config.height == 0 || config.title.contains('\0') {
        return Err(AppError::new(AppStage::Configuration,
            std::io::Error::new(std::io::ErrorKind::InvalidInput,
                "window dimensions must be positive and title must not contain NUL")));
    }
    Ok(())
}
