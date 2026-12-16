use std::{ffi::c_void, slice, thread};

use super::error::{ffi_boundary, set_last_error};
use super::OxideStatus;

const PUSH_CONSTANT: u8 = 1;
const PUSH_INDEX: u8 = 2;
const PUSH_SCALAR: u8 = 3;
const LOAD_BUFFER: u8 = 4;
const ADD: u8 = 5;
const SUBTRACT: u8 = 6;
const MULTIPLY: u8 = 7;
const DIVIDE: u8 = 8;
const NEGATE: u8 = 9;
const STORE_BUFFER: u8 = 10;
const END: u8 = 255;
const MAX_STACK: usize = 64;

#[repr(C)]
#[derive(Clone, Copy)]
pub struct OxideNativeBuffer {
    pub data: *mut c_void,
    pub length: usize,
}

#[derive(Clone, Copy)]
struct BufferView {
    address: usize,
    length: usize,
}

fn invalid(message: impl Into<String>) -> OxideStatus {
    set_last_error(message);
    OxideStatus::InvalidArgument
}

fn read_index(program: &[u8], cursor: &mut usize) -> Result<usize, String> {
    if *cursor + 2 > program.len() {
        return Err("native program ends inside an operand".into());
    }
    let value = u16::from_le_bytes([program[*cursor], program[*cursor + 1]]) as usize;
    *cursor += 2;
    Ok(value)
}

fn validate(program: &[u8], buffer_count: usize, scalar_count: usize) -> Result<(), String> {
    let mut cursor = 0;
    let mut depth = 0usize;
    let mut stores = 0usize;
    while cursor < program.len() {
        let operation = program[cursor];
        cursor += 1;
        match operation {
            PUSH_CONSTANT => {
                if cursor + 8 > program.len() {
                    return Err("native constant is truncated".into());
                }
                cursor += 8;
                depth += 1;
            }
            PUSH_INDEX => depth += 1,
            PUSH_SCALAR => {
                let index = read_index(program, &mut cursor)?;
                if index >= scalar_count {
                    return Err("native program references a missing scalar".into());
                }
                depth += 1;
            }
            LOAD_BUFFER => {
                let index = read_index(program, &mut cursor)?;
                if index >= buffer_count {
                    return Err("native program references a missing buffer".into());
                }
                depth += 1;
            }
            ADD | SUBTRACT | MULTIPLY | DIVIDE => {
                if depth < 2 {
                    return Err("native expression stack underflow".into());
                }
                depth -= 1;
            }
            NEGATE => {
                if depth < 1 {
                    return Err("native expression stack underflow".into());
                }
            }
            STORE_BUFFER => {
                let index = read_index(program, &mut cursor)?;
                if index >= buffer_count {
                    return Err("native program writes a missing buffer".into());
                }
                if depth < 1 {
                    return Err("native store has no value".into());
                }
                depth -= 1;
                stores += 1;
            }
            END => {
                if cursor != program.len() {
                    return Err("native program has bytes after its terminator".into());
                }
                if depth != 0 {
                    return Err("native program leaves unused expression values".into());
                }
                if stores == 0 {
                    return Err("native program does not write a buffer".into());
                }
                return Ok(());
            }
            _ => return Err(format!("native program contains unknown opcode {operation}")),
        }
        if depth > MAX_STACK {
            return Err("native expression is too deeply nested".into());
        }
    }
    Err("native program has no terminator".into())
}

unsafe fn execute_iteration(
    program: &[u8],
    buffers: &[BufferView],
    scalars: &[f64],
    index: usize,
) {
    let mut stack = [0.0; MAX_STACK];
    let mut depth = 0usize;
    let mut cursor = 0usize;
    loop {
        let operation = program[cursor];
        cursor += 1;
        match operation {
            PUSH_CONSTANT => {
                let bytes: [u8; 8] = program[cursor..cursor + 8].try_into().unwrap();
                cursor += 8;
                stack[depth] = f64::from_le_bytes(bytes);
                depth += 1;
            }
            PUSH_INDEX => {
                stack[depth] = index as f64;
                depth += 1;
            }
            PUSH_SCALAR => {
                let value = u16::from_le_bytes([program[cursor], program[cursor + 1]]) as usize;
                cursor += 2;
                stack[depth] = scalars[value];
                depth += 1;
            }
            LOAD_BUFFER => {
                let value = u16::from_le_bytes([program[cursor], program[cursor + 1]]) as usize;
                cursor += 2;
                stack[depth] = unsafe { *((buffers[value].address as *const f64).add(index)) };
                depth += 1;
            }
            ADD | SUBTRACT | MULTIPLY | DIVIDE => {
                depth -= 1;
                stack[depth - 1] = match operation {
                    ADD => stack[depth - 1] + stack[depth],
                    SUBTRACT => stack[depth - 1] - stack[depth],
                    MULTIPLY => stack[depth - 1] * stack[depth],
                    _ => stack[depth - 1] / stack[depth],
                };
            }
            NEGATE => stack[depth - 1] = -stack[depth - 1],
            STORE_BUFFER => {
                let value = u16::from_le_bytes([program[cursor], program[cursor + 1]]) as usize;
                cursor += 2;
                depth -= 1;
                unsafe { *((buffers[value].address as *mut f64).add(index)) = stack[depth]; }
            }
            END => return,
            _ => unreachable!(),
        }
    }
}

fn execute_range(
    program: &[u8],
    buffers: &[BufferView],
    scalars: &[f64],
    range: std::ops::Range<usize>,
) {
    for index in range {
        unsafe { execute_iteration(program, buffers, scalars, index); }
    }
}

#[unsafe(no_mangle)]
pub unsafe extern "C" fn oxide_native_execute_f64(
    program: *const u8,
    program_length: usize,
    buffers: *const OxideNativeBuffer,
    buffer_count: usize,
    scalars: *const f64,
    scalar_count: usize,
    iteration_count: usize,
    parallel: u8,
) -> OxideStatus {
    ffi_boundary(|| {
        if program.is_null()
            || (buffer_count != 0 && buffers.is_null())
            || (scalar_count != 0 && scalars.is_null())
        {
            return invalid("native execution received a null pointer");
        }
        let program = unsafe { slice::from_raw_parts(program, program_length) };
        let native_buffers = if buffer_count == 0 {
            &[]
        } else {
            unsafe { slice::from_raw_parts(buffers, buffer_count) }
        };
        let scalars = if scalar_count == 0 {
            &[]
        } else {
            unsafe { slice::from_raw_parts(scalars, scalar_count) }
        };
        if let Err(message) = validate(program, buffer_count, scalar_count) {
            return invalid(message);
        }

        let mut views = Vec::with_capacity(buffer_count);
        for buffer in native_buffers {
            if buffer.data.is_null() && buffer.length != 0 {
                return invalid("native Buffer data cannot be null");
            }
            if buffer.length < iteration_count {
                return invalid("native Buffer is shorter than the loop range");
            }
            views.push(BufferView {
                address: buffer.data as usize,
                length: buffer.length,
            });
        }
        for left in 0..views.len() {
            for right in left + 1..views.len() {
                let a = views[left];
                let b = views[right];
                let a_end = a.address.saturating_add(a.length.saturating_mul(8));
                let b_end = b.address.saturating_add(b.length.saturating_mul(8));
                if a.address != b.address && a.address < b_end && b.address < a_end {
                    return invalid("native Buffers may alias exactly, but partially overlapping views are unsafe");
                }
            }
        }
        if iteration_count == 0 {
            return OxideStatus::Ok;
        }
        let workers = if parallel == 0 {
            1
        } else {
            thread::available_parallelism()
                .map_or(1, usize::from)
                .min(iteration_count)
        };
        if workers == 1 || iteration_count < 1024 {
            execute_range(program, &views, scalars, 0..iteration_count);
        } else {
            let chunk = iteration_count.div_ceil(workers);
            thread::scope(|scope| {
                for start in (0..iteration_count).step_by(chunk) {
                    let end = (start + chunk).min(iteration_count);
                    let views = &views;
                    scope.spawn(move || execute_range(program, views, scalars, start..end));
                }
            });
        }
        OxideStatus::Ok
    })
}
