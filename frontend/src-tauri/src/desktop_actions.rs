use std::time::{Duration, Instant};
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Action { Calculator, Notepad, SystemInfo, WorkspaceInfo }
impl Action {
    pub fn preview(self) -> &'static str {
        match self {
            Self::Calculator => "Launch Windows Calculator (no arguments)",
            Self::Notepad => "Launch Windows Notepad (no arguments)",
            Self::SystemInfo => "Show OS and CPU architecture only",
            Self::WorkspaceInfo => "Show metadata of the JARVIS app data directory only",
        }
    }
    pub fn executable(self) -> Option<&'static str> {
        match self { Self::Calculator => Some("calc.exe"), Self::Notepad => Some("notepad.exe"), _ => None }
    }
}
#[derive(Default)]
pub struct Approval { pending: Option<(Action, Instant)> }
impl Approval {
    pub fn preview(&mut self, action: Action) { self.pending = Some((action, Instant::now())); }
    pub fn reject(&mut self) { self.pending = None; }
    pub fn consume(&mut self) -> Option<Action> {
        self.pending.take().filter(|(_, at)| at.elapsed() <= Duration::from_secs(30)).map(|(a,_)|a)
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test] fn no_implicit_approval() { assert_eq!(Approval::default().consume(),None); }
    #[test] fn single_use() { let mut a=Approval::default(); a.preview(Action::Calculator); assert_eq!(a.consume(),Some(Action::Calculator)); assert_eq!(a.consume(),None); }
    #[test] fn rejection() { let mut a=Approval::default(); a.preview(Action::Notepad); a.reject(); assert_eq!(a.consume(),None); }
    #[test] fn expired() { let mut a=Approval{pending:Some((Action::Calculator,Instant::now()-Duration::from_secs(31)))}; assert_eq!(a.consume(),None); }
    #[test] fn replacement() { let mut a=Approval::default(); a.preview(Action::Calculator); a.preview(Action::SystemInfo); assert_eq!(a.consume(),Some(Action::SystemInfo)); }
    #[test] fn fixed_executables() { assert_eq!(Action::Calculator.executable(),Some("calc.exe")); assert_eq!(Action::Notepad.executable(),Some("notepad.exe")); assert_eq!(Action::WorkspaceInfo.executable(),None); }
}
