"""
Drury - Assessment Report Upload (With Proxy)
URL: https://www.drury.edu/academic-affairs/forms/assessment-report/
PDF: aeb04cd3e4c78bd0f786e0de8c616ad2.pdf
"""

import time
import json
import os
import re
from pathlib import Path
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# ============================================================
# CONFIGURATION
# ============================================================
BASE_DIR = Path(__file__).resolve().parent
TARGET_URL = "https://www.drury.edu/academic-affairs/forms/assessment-report/"
PDF_NAME = "aeb04cd3e4c78bd0f786e0de8c616ad2.pdf"
PDF_PATH = BASE_DIR / "input_pdfs" / PDF_NAME

# ✅ PROXY DETAILS
IP = "38.154.191.183"
PORT = 8760
USER = "xgxowcgc"
PASS = "h6r17blc86s8"

# ============================================================
# CREATE PROXY EXTENSION
# ============================================================
def create_proxy_extension():
    ext_dir = BASE_DIR / "proxy_ext"
    os.makedirs(ext_dir, exist_ok=True)
    
    manifest = {
        "version": "1.0.0",
        "manifest_version": 3,
        "name": "Chrome Proxy",
        "permissions": [
            "proxy",
            "tabs",
            "storage",
            "webRequest",
            "webRequestAuthProvider"
        ],
        "host_permissions": ["<all_urls>"],
        "background": {
            "service_worker": "background.js"
        }
    }
    
    background = f"""
    const config = {{
        mode: "fixed_servers",
        rules: {{
            singleProxy: {{
                scheme: "http",
                host: "{IP}",
                port: parseInt({PORT})
            }}
        }}
    }};
    
    chrome.proxy.settings.set({{
        value: config,
        scope: "regular"
    }}, () => {{
        console.log("Proxy configured");
    }});
    
    chrome.webRequest.onAuthRequired.addListener(
        (details, callback) => {{
            callback({{
                authCredentials: {{
                    username: "{USER}",
                    password: "{PASS}"
                }}
            }});
        }},
        {{urls: ["<all_urls>"]}},
        ["blocking"]
    );
    """
    
    with open(ext_dir / "manifest.json", "w") as f:
        json.dump(manifest, f)
    with open(ext_dir / "background.js", "w") as f:
        f.write(background)
    
    print(f"✅ Proxy extension created: {ext_dir}")
    return str(ext_dir.absolute())

# ============================================================
# MAIN FUNCTION
# ============================================================
def main():
    print("\n" + "="*70)
    print("📄 DRURY - ASSESSMENT REPORT UPLOAD (WITH PROXY)")
    print("="*70)
    print(f"📁 Target: {TARGET_URL}")
    print(f"📄 PDF: {PDF_NAME}")
    print(f"🌐 Proxy: {IP}:{PORT}")
    print("="*70)
    print("ℹ️  180 second polling - URL milte hi exit")
    print("="*70)
    
    # Check PDF
    if not PDF_PATH.exists():
        print(f"❌ PDF not found: {PDF_PATH}")
        return
    
    # Create proxy extension
    print("\n🔧 Creating proxy extension...")
    ext_path = create_proxy_extension()
    print(f"✅ Extension: {ext_path}")
    
    # Launch Chrome with proxy
    print("\n🌐 Launching Chrome with proxy...")
    options = uc.ChromeOptions()
    options.add_argument(f"--load-extension={ext_path}")
    options.add_argument("--start-maximized")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--ignore-certificate-errors")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    
    driver = uc.Chrome(options=options)
    
    try:
        # ============================================================
        # INJECT MONITOR SCRIPT
        # ============================================================
        driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
            "source": """
            (() => {
                window.__pdf_url = null;
                window.__upload_done = false;
                
                const capture = (txt) => {
                    if (!txt) return;
                    
                    let m = txt.match(/https?:\\/\\/[^"']+\\.pdf/);
                    if (m) {
                        window.__pdf_url = m[0].replace(/\\\\\\//g, "/");
                        window.__upload_done = true;
                        console.log('✅ URL captured:', window.__pdf_url);
                        return;
                    }
                    
                    try {
                        let j = JSON.parse(txt);
                        let s = JSON.stringify(j);
                        let x = s.match(/https?:\\/\\/[^"']+\\.pdf/);
                        if (x) {
                            window.__pdf_url = x[0].replace(/\\\\\\//g, "/");
                            window.__upload_done = true;
                            console.log('✅ URL from JSON:', window.__pdf_url);
                        }
                    } catch(e) {}
                };
                
                const open = XMLHttpRequest.prototype.open;
                const send = XMLHttpRequest.prototype.send;
                
                XMLHttpRequest.prototype.open = function() {
                    this.addEventListener("load", () => {
                        capture(this.responseText);
                    });
                    return open.apply(this, arguments);
                };
                
                XMLHttpRequest.prototype.send = function() {
                    return send.apply(this, arguments);
                };
                
                const obs = new MutationObserver(() => {
                    if (window.__pdf_url) return;
                    
                    document.querySelectorAll("input, a, [data-file]").forEach(e => {
                        let v = e.value || e.href || e.getAttribute('data-file') || "";
                        if (v && v.includes(".pdf")) {
                            window.__pdf_url = v;
                            window.__upload_done = true;
                            console.log('✅ URL from DOM:', v);
                        }
                    });
                });
                
                obs.observe(document.documentElement, {
                    subtree: true,
                    childList: true,
                    attributes: true
                });
                
                console.log('✅ Monitor script injected');
            })();
            """
        })
        
        # ============================================================
        # NAVIGATE
        # ============================================================
        print(f"\n🌐 Opening: {TARGET_URL}")
        driver.get(TARGET_URL)
        
        WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.TAG_NAME, "body"))
        )
        time.sleep(3)
        
        # ============================================================
        # CLEAR PREVIOUS UPLOADS
        # ============================================================
        print("\n🗑️  Clearing previous uploads...")
        try:
            remove_btns = driver.find_elements(By.CSS_SELECTOR, 
                ".wpforms-remove-file, .remove-file, [class*='remove']")
            for btn in remove_btns:
                if btn.is_displayed() and btn.is_enabled():
                    driver.execute_script("arguments[0].click();", btn)
                    time.sleep(1)
        except:
            pass
        
        try:
            file_inputs = driver.find_elements(By.CSS_SELECTOR, "input[type='file']")
            for inp in file_inputs:
                driver.execute_script("arguments[0].value = '';", inp)
        except:
            pass
        
        # ============================================================
        # FIND FILE INPUT
        # ============================================================
        file_input = None
        selectors = [
            "input[type='file'][accept*='.pdf']",
            "input[type='file']",
            ".wpforms-file-upload input",
            "input[name*='file']",
        ]
        
        for selector in selectors:
            try:
                elements = driver.find_elements(By.CSS_SELECTOR, selector)
                for elem in elements:
                    if elem.is_enabled():
                        file_input = elem
                        break
                if file_input:
                    print(f"✅ Found file input: {selector}")
                    break
            except:
                continue
        
        if not file_input:
            inputs = driver.find_elements(By.XPATH, "//input[@type='file']")
            if inputs:
                file_input = inputs[0]
                print("✅ Found file input via XPath")
            else:
                raise Exception("No file input found")
        
        driver.execute_script("""
            arguments[0].style.display = 'block';
            arguments[0].style.visibility = 'visible';
            arguments[0].style.opacity = '1';
            arguments[0].style.height = 'auto';
            arguments[0].style.width = 'auto';
            arguments[0].style.position = 'relative';
            arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});
        """, file_input)
        
        time.sleep(1)
        
        # ============================================================
        # UPLOAD PDF
        # ============================================================
        print(f"\n📤 Uploading: {PDF_PATH.name}")
        file_input.send_keys(str(PDF_PATH))
        print("✅ PDF uploaded!")
        time.sleep(3)
        
        # ============================================================
        # POLLING - 180 SECONDS
        # ============================================================
        print("\n📡 Capturing upload URL...")
        print("⏳ Polling for 180 seconds...")
        
        deadline = time.time() + 180
        pdf_url = None
        
        while time.time() < deadline:
            elapsed = int(time.time() - (deadline - 180))
            remaining = int(deadline - time.time())
            
            if elapsed % 10 == 0 and elapsed > 0:
                print(f"   ⏳ {elapsed}s elapsed - {remaining}s remaining")
            
            url = driver.execute_script("return window.__pdf_url")
            if url:
                pdf_url = url
                print(f"\n✅ URL captured after {elapsed}s!")
                break
            
            time.sleep(1)
        else:
            print("\n❌ URL NOT FOUND after 180 seconds")
        
        # ============================================================
        # SAVE SCREENSHOT
        # ============================================================
        driver.save_screenshot(str(BASE_DIR / "drury_result.png"))
        print("📸 Screenshot saved")
        
        # ============================================================
        # RESULTS
        # ============================================================
        print("\n" + "="*70)
        if pdf_url:
            pdf_url = pdf_url.replace('\\/', '/')
            print("✅ SUCCESS!")
            print(f"🔗 PDF URL: {pdf_url}")
            with open(BASE_DIR / "drury_url.txt", "w") as f:
                f.write(pdf_url)
            print(f"📁 URL saved to: drury_url.txt")
        else:
            print("⚠️ Upload completed but URL not captured")
            print("💡 Check screenshot")
        print("="*70)
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        driver.quit()
        print("✅ Browser closed")

if __name__ == "__main__":
    main()