// Queries normally fit entirely in this stack-local storage. Pathological deep
// trees spill safely rather than imposing a query limit or truncating results.
pub(super) struct QueryStack<T: Copy + Default> {
    local: [T;64],
    len: usize,
    overflow: Vec<T>,
}
impl<T: Copy + Default> QueryStack<T> {
    pub fn new() -> Self {Self {local:[T::default();64],len:0,overflow:Vec::new()}}
    pub fn push(&mut self,value:T) {
        if self.len<self.local.len() {self.local[self.len]=value;self.len+=1;}
        else {self.overflow.push(value);}
    }
    pub fn pop(&mut self)->Option<T> {
        if let Some(value)=self.overflow.pop() {return Some(value);}
        if self.len==0 {return None;}
        self.len-=1;Some(self.local[self.len])
    }
}
