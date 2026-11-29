//! Thread-local allocation accounting used only by the private test harness.
use std::{alloc::{GlobalAlloc,Layout,System},cell::Cell};
#[derive(Clone,Copy,Default,Debug)]
pub(crate) struct Counts {pub allocations:u64,pub bytes:u64}
thread_local! {static ACTIVE:Cell<Option<Counts>>=const{Cell::new(None)};}
struct Counting;
#[global_allocator]
static ALLOCATOR:Counting=Counting;
fn record(bytes:usize) {let _=ACTIVE.try_with(|cell| {if let Some(mut value)=cell.get(){value.allocations+=1;value.bytes+=bytes as u64;cell.set(Some(value));}});}
unsafe impl GlobalAlloc for Counting {
    unsafe fn alloc(&self,layout:Layout)->*mut u8 {let result=unsafe{System.alloc(layout)};if !result.is_null(){record(layout.size());}result}
    unsafe fn alloc_zeroed(&self,layout:Layout)->*mut u8 {let result=unsafe{System.alloc_zeroed(layout)};if !result.is_null(){record(layout.size());}result}
    unsafe fn realloc(&self,pointer:*mut u8,layout:Layout,size:usize)->*mut u8 {let result=unsafe{System.realloc(pointer,layout,size)};if !result.is_null(){record(size);}result}
    unsafe fn dealloc(&self,pointer:*mut u8,layout:Layout){unsafe{System.dealloc(pointer,layout)}}
}
pub(crate) fn measure<T>(run:impl FnOnce()->T)->(T,Counts) {
    struct Reset;
    impl Drop for Reset {fn drop(&mut self){ACTIVE.with(|cell|cell.set(None));}}
    ACTIVE.with(|cell|{assert!(cell.get().is_none());cell.set(Some(Counts::default()));});
    let reset=Reset;let result=run();let counts=ACTIVE.with(|cell|cell.get().unwrap());drop(reset);(result,counts)
}

#[test]
fn allocation_counter_records_only_the_active_window() {
    let (_,counts)=measure(||{std::hint::black_box(vec![3u8;64]);});
    assert!(counts.allocations>=1);assert!(counts.bytes>=64);
    let (_,idle)=measure(||{std::hint::black_box(42u64);});
    assert_eq!(idle.allocations,0);
}
