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

use std::{io::{self, Write}, path::Path, fs::OpenOptions};
pub fn audit(root: &Path, action: Action, outcome: &str) -> io::Result<()> {
    std::fs::create_dir_all(root)?;
    let mut file=OpenOptions::new().create(true).append(true).open(root.join("desktop-actions.log"))?;
    let timestamp=std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap_or_default().as_secs();
    writeln!(file,"{timestamp}\t{action:?}\t{outcome}")?;
    file.sync_data()
}
pub fn execute(root: &Path, action: Action) -> io::Result<String> {
    audit(root,action,"approved")?;
    let result=perform(root,action);
    audit(root,action,if result.is_ok() {"completed"} else {"failed"})?;
    result
}
fn perform(root: &Path, action: Action) -> io::Result<String> {
    match action {
        Action::SystemInfo => Ok(format!("OS: {}; architecture: {}",std::env::consts::OS,std::env::consts::ARCH)),
        Action::WorkspaceInfo => {
            let meta=std::fs::symlink_metadata(root)?;
            if !meta.is_dir() || meta.file_type().is_symlink() { return Err(io::Error::new(io::ErrorKind::PermissionDenied,"Not a directory")); }
            Ok("JARVIS application data directory exists. No file contents read.".into())
        },
        _ => launch(action.executable().ok_or_else(||io::Error::new(io::ErrorKind::PermissionDenied,"Not allowed"))?),
    }
}
#[cfg(windows)]
fn launch(name: &str) -> io::Result<String> {
    use std::os::windows::ffi::OsStringExt;
    let mut buffer=[0u16;32768];
    let n=unsafe { windows_sys::Win32::System::SystemInformation::GetSystemDirectoryW(buffer.as_mut_ptr(),buffer.len() as u32) } as usize;
    if n==0 || n>=buffer.len(){return Err(io::Error::last_os_error());}
    let path=std::path::PathBuf::from(std::ffi::OsString::from_wide(&buffer[..n])).join(name);
    std::process::Command::new(path).spawn()?;
    Ok("Application launch requested.".into())
}
#[cfg(not(windows))]
fn launch(_: &str) -> io::Result<String> { Err(io::Error::new(io::ErrorKind::Unsupported,"Windows only")) }
