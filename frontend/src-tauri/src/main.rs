#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]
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
            let menu = Menu::with_items(app, &[&show_item, &hide, &voice, &startup, &disable, &quit])?;
            let mut rgba = vec![0u8; 32*32*4];
            for y in 0..32 { for x in 0..32 {
                let d = ((x as i32-16).pow(2)+(y as i32-16).pow(2)) as f32;
                if d >= 100.0 && d <= 225.0 { let i=(y*32+x)*4; rgba[i..i+4].copy_from_slice(&[35,145,255,255]); }
            }}
            TrayIconBuilder::new().icon(Image::new_owned(rgba,32,32)).tooltip("JARVIS").menu(&menu)
                .on_menu_event(|app,event| match event.id.as_ref() {
                    "show" => show(app,false),
                    "hide" => { if let Some(w)=app.get_webview_window("main"){ let _=w.eval("window.dispatchEvent(new Event('jarvis-suspend'))"); let _=w.hide(); } },
                    "voice" => show(app,true),
                    "startup" => { if let Err(e)=app.autolaunch().enable(){ eprintln!("Startup enable failed: {e}"); } },
                    "disable-startup" => { if let Err(e)=app.autolaunch().disable(){ eprintln!("Startup disable failed: {e}"); } },
                    "quit" => app.exit(0),
                    _ => {}
                }).build(app)?;
            if let Err(e)=app.global_shortcut().register("Ctrl+Shift+J") { eprintln!("Shortcut unavailable: {e}"); }
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("JARVIS desktop startup failed");
}
