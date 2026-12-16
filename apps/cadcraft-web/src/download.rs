//! Browser downloads: hand bytes to the user as a file, through web-sys only (a `Blob`, an object
//! URL and a temporary `<a download>` link). This is the web's file route for everything that
//! produces a file: drawing saves today (installed as the engine's
//! [`cadcraft_engine::cmd::file::set_deliver`] hook), plots next.

use wasm_bindgen::JsCast as _;
use web_sys::js_sys;

/// How long the object URL stays valid after the click; browsers read it asynchronously.
const REVOKE_AFTER_MS: i32 = 60_000;

/// Start a browser download of `bytes` as a file called `name` with MIME type `mime`.
///
/// `Ok` once the download was triggered. Where it lands (or whether the user cancels a "save as"
/// prompt of the browser) is up to the browser and can't be observed from the page.
pub fn download(name: &str, mime: &str, bytes: &[u8]) -> Result<(), String> {
    if name.trim().is_empty() {
        return Err("a file name is required".into());
    }
    let window = web_sys::window().ok_or("no browser window")?;
    let document = window.document().ok_or("no browser document")?;
    let body = document.body().ok_or("the page has no body")?;
    let parts = js_sys::Array::of1(&js_sys::Uint8Array::from(bytes));
    let options = web_sys::BlobPropertyBag::new();
    let printing = mime == "application/x-cadcraft-print-pdf";
    options.set_type(if printing { "application/pdf" } else { mime });
    let blob = web_sys::Blob::new_with_u8_array_sequence_and_options(&parts, &options).map_err(js_error)?;
    let url = web_sys::Url::create_object_url_with_blob(&blob).map_err(js_error)?;
    if printing {
        match offer_pdf_preview(&document, &body, &url, name) {
            Ok(()) => return Ok(()),
            Err(error) => log::warn!("PDF preview unavailable, downloading instead: {error}"),
        }
    }
    if let Err(e) = click_link(&document, &body, &url, name) {
        let _ = web_sys::Url::revoke_object_url(&url);
        return Err(e);
    }
    let later = url.clone();
    let revoke = wasm_bindgen::closure::Closure::once_into_js(move || {
        let _ = web_sys::Url::revoke_object_url(&later);
    });
    if window.set_timeout_with_callback_and_timeout_and_arguments_0(revoke.unchecked_ref(), REVOKE_AFTER_MS).is_err() {
        let _ = web_sys::Url::revoke_object_url(&url);
    }
    Ok(())
}

fn click_link(document: &web_sys::Document, body: &web_sys::HtmlElement, url: &str, name: &str) -> Result<(), String> {
    let link = document
        .create_element("a")
        .map_err(js_error)?
        .dyn_into::<web_sys::HtmlAnchorElement>()
        .map_err(|_| "could not create a download link".to_string())?;
    link.set_href(url);
    link.set_download(name);
    link.set_attribute("style", "display:none").map_err(js_error)?;
    body.append_child(&link).map_err(js_error)?;
    link.click();
    link.remove();
    Ok(())
}

fn js_error(e: wasm_bindgen::JsValue) -> String {
    e.as_string().unwrap_or_else(|| format!("{e:?}"))
}


 // Keep the vector PDF in memory. A user-activated link opens the native PDF
 // viewer, which owns printer selection and actual-size printing.
 fn offer_pdf_preview(document: &web_sys::Document, body: &web_sys::HtmlElement, url: &str, name: &str) -> Result<(), String> {
     let panel = document.create_element("div").map_err(js_error)?;
     panel.set_id("cadcraft-pdf-print");
     panel.set_attribute("data-pdf-url", url).map_err(js_error)?;
     panel.set_attribute("style", "position:fixed;right:20px;bottom:48px;z-index:2147483647;background:#fff;color:#222;padding:16px;border:1px solid #888;border-radius:8px;font:15px sans-serif;max-width:320px;box-shadow:0 2px 12px #0004").map_err(js_error)?;
     let note = document.create_element("p").map_err(js_error)?;
     note.set_text_content(Some("開啟預覽後按列印圖示（或 Ctrl+P），選擇實體印表機、相同紙張、實際大小（100%），關閉符合紙張及自動縮放。"));
     panel.append_child(&note).map_err(js_error)?;
     for (label, download_file) in [("開啟印表機列印預覽", false), ("下載 PDF", true)] {
         let link = document.create_element("a").map_err(js_error)?
             .dyn_into::<web_sys::HtmlAnchorElement>().map_err(|_| "could not create PDF link".to_string())?;
         link.set_href(url);
         link.set_text_content(Some(label));
         if download_file { link.set_download(name); } else { link.set_target("_blank"); link.set_rel("noopener"); }
         link.set_attribute("style", "display:inline-block;margin:4px;padding:8px;background:#245b91;color:white;border-radius:4px;text-decoration:none").map_err(js_error)?;
         panel.append_child(&link).map_err(js_error)?;
     }
     let close = document.create_element("button").map_err(js_error)?;
     close.set_text_content(Some("關閉"));
     let panel_copy = panel.clone();
     let close_cb = wasm_bindgen::closure::Closure::once_into_js(move || { panel_copy.remove(); });
     close.add_event_listener_with_callback("click", close_cb.unchecked_ref()).map_err(js_error)?;
     panel.append_child(&close).map_err(js_error)?;
     if let Some(old) = document.get_element_by_id("cadcraft-pdf-print") {
         old.remove();
     }
     body.append_child(&panel).map_err(js_error)?;
     // Leave opened viewer URLs valid for the document lifetime; revoking them
     // while a PDF viewer is loading can break printing in some browsers.
     Ok(())
 }
