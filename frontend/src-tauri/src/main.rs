#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]
mod desktop_actions;
use desktop_actions::{Action, Approval};
use std::sync::Mutex;
use tauri::{Manager, menu::{Menu, MenuItem}, tray::TrayIconBuilder, image::Image};
use tauri_plugin_global_shortcut::{GlobalShortcutExt, ShortcutState};
use tauri_plugin_autostart::ManagerExt;

fn show(app: &tauri::AppHandle, voice: bool) {
    if let Some(w) = app.get_webview_window("main") {
        let _ = w.unminimize();
        let _ = w.show();
        let _ = w.set_focus();
        if voice { let _ = w.eval("window.dispatchEvent(new Event('jarvis-quick-voice'))"); }
    }
}
fn main() {
    tauri::Builder::default()
        .plugin(tauri_plugin_autostart::Builder::new().build())
        .plugin(tauri_plugin_global_shortcut::Builder::new().with_handler(|app, _, event| {
            if event.state() == ShortcutState::Pressed { show(app, true); }
        }).build())
        .setup(|app| {
            let show_item = MenuItem::with_id(app, "show", "Show JARVIS", true, None::<&str>)?;
            let hide = MenuItem::with_id(app, "hide", "Hide JARVIS", true, None::<&str>)?;
            let voice = MenuItem::with_id(app, "voice", "Quick voice access", true, None::<&str>)?;
            let startup = MenuItem::with_id(app, "startup", "Enable launch at sign-in", true, None::<&str>)?;
            let disable = MenuItem::with_id(app, "disable-startup", "Disable launch at sign-in", true, None::<&str>)?;
            let quit = MenuItem::with_id(app, "quit", "Quit JARVIS", true, None::<&str>)?;
            let calc = MenuItem::with_id(app, "calc", Action::Calculator.preview(), true, None::<&str>)?;
            let notes = MenuItem::with_id(app, "notes", Action::Notepad.preview(), true, None::<&str>)?;
            let info = MenuItem::with_id(app, "info", Action::SystemInfo.preview(), true, None::<&str>)?;
            let files = MenuItem::with_id(app, "files", Action::WorkspaceInfo.preview(), true, None::<&str>)?;
            let approve = MenuItem::with_id(app, "approve", "No pending desktop action", false, None::<&str>)?;
            let reject = MenuItem::with_id(app, "reject", "Reject pending desktop action", true, None::<&str>)?;
            let status = MenuItem::with_id(app, "status", "Desktop actions idle", false, None::<&str>)?;
            let pending = Mutex::new(Approval::default());
            let menu = Menu::with_items(app, &[&show_item, &hide, &voice, &startup, &disable, &calc, &notes, &info, &files, &approve, &reject, &status, &quit])?;
            let mut rgba = vec![0u8; 32*32*4];
            for y in 0..32 { for x in 0..32 {
                let d = ((x as i32-16).pow(2)+(y as i32-16).pow(2)) as f32;
                if d >= 100.0 && d <= 225.0 { let i=(y*32+x)*4; rgba[i..i+4].copy_from_slice(&[35,145,255,255]); }
            }}
            TrayIconBuilder::new().icon(Image::new_owned(rgba,32,32)).tooltip("JARVIS").menu(&menu)
                .on_menu_event(move |app,event| match event.id.as_ref() {
                    "show" => show(app,false),
                    "hide" => { if let Some(w)=app.get_webview_window("main"){ let _=w.eval("window.dispatchEvent(new Event('jarvis-suspend'))"); let _=w.hide(); } },
                    "voice" => show(app,true),
                    "startup" => { if let Err(e)=app.autolaunch().enable(){ eprintln!("Startup enable failed: {e}"); } },
                    "disable-startup" => { if let Err(e)=app.autolaunch().disable(){ eprintln!("Startup disable failed: {e}"); } },
                    "calc" | "notes" | "info" | "files" => {
                        let action = match event.id.as_ref() { "calc"=>Action::Calculator, "notes"=>Action::Notepad, "info"=>Action::SystemInfo, _=>Action::WorkspaceInfo };
                        if let Ok(mut gate)=pending.lock() {
                            gate.reject();
                            let _=approve.set_enabled(false);
                            if approve.set_text(format!("Approve: {}",action.preview())).is_ok() && approve.set_enabled(true).is_ok() {
                                gate.preview(action);
                                let _=status.set_text("Awaiting explicit approval (30 seconds)");
                            }
                        }
                    },
                    "approve" => {
                        if let Ok(mut gate)=pending.lock() {
                            let action=gate.consume();
                            let _=approve.set_enabled(false);
                            let _=approve.set_text("No pending desktop action");
                            let result=match action {
                                Some(a)=>app.path().app_data_dir().map_err(|e|e.to_string()).and_then(|root|desktop_actions::execute(&root,a).map_err(|e|e.to_string())),
                                None=>Err("Approval missing or expired".into())
                            };
                            let _=status.set_text(result.unwrap_or_else(|_|"Action failed or expired; check audit before retry".into()));
                        }
                    },
                    "reject" => {
                        if let Ok(mut gate)=pending.lock(){gate.reject();}
                        let _=approve.set_enabled(false);
                        let _=approve.set_text("No pending desktop action");
                        let _=status.set_text("Action rejected");
                    },
                    "quit" => app.exit(0),
                    _ => {}
                }).build(app)?;
            if let Err(e)=app.global_shortcut().register("Ctrl+Shift+J") { eprintln!("Shortcut unavailable: {e}"); }
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("JARVIS desktop startup failed");
}
