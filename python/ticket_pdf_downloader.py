import os
import re
import threading
import traceback
from datetime import datetime
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext

from playwright.sync_api import sync_playwright

# ==========================================================
# CONFIG TO CONFIRM
# ==========================================================
LOGIN_URL = "YOUR_TICKET_SYSTEM_URL"          # TODO add login URL
BASE_REPORT_URL = "YOUR_TICKET_SYSTEM_URL/print_bug.aspx?id="    # TODO add base URL ending just before the 5 digit ID
USERNAME = "YOUR_USERNAME_HERE"           # TODO add username
PASSWORD = "samplepassword"           # TODO add password

TIMEOUT = 60_000
SLOW_MO = 120

# ==========================================================
# SELECTORS FROM YOUR NEW SCRIPT
# ==========================================================
USERNAME_INPUT = "#user"
PASSWORD_INPUT = "#pw"
LOGIN_BUTTON = "input.btn"
REPORT_CONTAINER = "app-bugs-list"
EXPORT_BUTTON = "button:has(span:text('Export'))"

# ==========================================================
# IMPORTANT PLACEHOLDERS TO CONFIRM
# ==========================================================
# Use a selector that proves the individual target page is fully loaded
# before saving to PDF.
TARGET_PAGE_READY_SELECTOR = ""   # TODO confirm this selector

# Optional selector to confirm login landed successfully.
# Leave blank if networkidle is enough.
POST_LOGIN_READY_SELECTOR = ""    # TODO optional

# Optional extra wait after target page load in milliseconds
# Use this if the page visually finishes rendering after network is idle.
EXTRA_RENDER_WAIT_MS = 1500

# PDF settings
PDF_PRINT_BACKGROUND = True
PDF_FORMAT = "A4"   # can be A4, Letter, etc.

# ==========================================================
# HELPERS
# ==========================================================
def timestamp_now():
    return datetime.now().strftime("%Y%m%d_%H%M%S")

def is_valid_id(text: str) -> bool:
    return bool(re.fullmatch(r"\d{5}", text))

def parse_ids(raw: str):
    parts = [p.strip() for p in raw.split(",") if p.strip()]
    invalid = [p for p in parts if not is_valid_id(p)]
    if invalid:
        raise ValueError(
            "Invalid ID input found. Each value must be exactly 5 digits.\n"
            f"Invalid values: {', '.join(invalid)}"
        )
    if not parts:
        raise ValueError("Please enter at least one 5 digit ID.")
    return parts

def ensure_folder(path: str):
    if not path:
        raise ValueError("Please select a download folder.")
    os.makedirs(path, exist_ok=True)

def make_log_file_path(folder: str):
    return os.path.join(folder, f"run_log_{timestamp_now()}.txt")

# ==========================================================
# GUI APP
# ==========================================================
class PdfBatchDownloaderApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Batch PDF Downloader")
        self.geometry("1000x720")

        self.status_var = tk.StringVar(value="Ready.")
        self.ids_var = tk.StringVar()
        self.folder_var = tk.StringVar()

        self.log_file_path = None
        self.is_running = False

        self._build_ui()

    def _build_ui(self):
        top = tk.Frame(self)
        top.pack(fill="x", padx=12, pady=10)

        tk.Label(top, text="Comma separated 5 digit IDs").grid(row=0, column=0, sticky="w")
        self.ids_entry = tk.Entry(top, textvariable=self.ids_var, width=90)
        self.ids_entry.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(2, 10))

        tk.Label(top, text="Download folder").grid(row=2, column=0, sticky="w")
        self.folder_entry = tk.Entry(top, textvariable=self.folder_var, width=75)
        self.folder_entry.grid(row=3, column=0, sticky="ew", pady=(2, 10))
        tk.Button(top, text="Browse", command=self.browse_folder, width=14).grid(row=3, column=1, padx=(10, 0))

        top.grid_columnconfigure(0, weight=1)

        button_row = tk.Frame(self)
        button_row.pack(fill="x", padx=12, pady=(0, 8))

        self.start_button = tk.Button(button_row, text="Start", command=self.start_process, width=16)
        self.start_button.pack(side="left")

        self.clear_button = tk.Button(button_row, text="Clear Log", command=self.clear_log, width=16)
        self.clear_button.pack(side="left", padx=(8, 0))

        tk.Label(self, textvariable=self.status_var, anchor="w").pack(fill="x", padx=12, pady=(0, 8))

        self.log_box = scrolledtext.ScrolledText(self, height=32, wrap="word")
        self.log_box.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        self._log("GUI initialized")
        self._log("Enter IDs, choose folder, then click Start")

    def browse_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            self.folder_var.set(folder)

    def clear_log(self):
        self.log_box.delete("1.0", tk.END)

    def _log(self, message: str):
        ts = datetime.now().strftime("%Y-%m-%d %I:%M:%S %p")
        line = f"[{ts}] {message}"
        self.log_box.insert(tk.END, line + "\n")
        self.log_box.see(tk.END)
        self.update_idletasks()

        if self.log_file_path:
            try:
                with open(self.log_file_path, "a", encoding="utf-8") as f:
                    f.write(line + "\n")
            except Exception:
                pass

    def set_status(self, text: str):
        self.status_var.set(text)
        self.update_idletasks()

    def start_process(self):
        if self.is_running:
            messagebox.showwarning("Already running", "A run is already in progress.")
            return

        try:
            ids = parse_ids(self.ids_var.get())
            folder = self.folder_var.get().strip()
            ensure_folder(folder)

            self.log_file_path = make_log_file_path(folder)
            self._log(f"Log file created at {self.log_file_path}")
            self._log(f"Validated {len(ids)} ID(s)")

            self.is_running = True
            self.start_button.config(state="disabled")
            self.set_status("Starting browser and login process")

            worker = threading.Thread(target=self.run_batch, args=(ids, folder), daemon=True)
            worker.start()

        except Exception as e:
            messagebox.showerror("Validation Error", str(e))

    def finish_run(self):
        self.is_running = False
        self.start_button.config(state="normal")

    def run_batch(self, ids, folder):
        try:
            self._log("Launching Playwright with visible Chromium")
            self.set_status("Launching browser")

            with sync_playwright() as p:
                browser = p.chromium.launch(
                    headless=False,
                    slow_mo=SLOW_MO
                )

                # Fresh context each run which acts like incognito
                context = browser.new_context(
                    accept_downloads=True,
                    viewport={"width": 1440, "height": 950}
                )

                page = context.new_page()
                page.set_default_timeout(TIMEOUT)

                # ==========================================================
                # LOGIN
                # ==========================================================
                self._log("Navigating to login page")
                self.set_status("Navigating to login page")
                page.goto(LOGIN_URL, wait_until="domcontentloaded")

                self._log("Entering credentials")
                self.set_status("Entering credentials")
                page.fill(USERNAME_INPUT, USERNAME)
                page.fill(PASSWORD_INPUT, PASSWORD)

                self._log("Submitting login")
                self.set_status("Logging in")
                page.click(LOGIN_BUTTON)

                page.wait_for_load_state("networkidle")

                if POST_LOGIN_READY_SELECTOR.strip():
                    self._log(f"Waiting for post login selector {POST_LOGIN_READY_SELECTOR}")
                    page.wait_for_selector(POST_LOGIN_READY_SELECTOR)

                self._log("Login successful")
                self.set_status("Login successful")

                total = len(ids)

                for idx, item_id in enumerate(ids, start=1):
                    target_url = f"{BASE_REPORT_URL}{item_id}"
                    pdf_path = os.path.join(folder, f"{item_id}.pdf")

                    self._log("")
                    self._log(f"Starting item {idx} of {total}")
                    self._log(f"ID {item_id}")
                    self._log(f"Navigating to {target_url}")
                    self.set_status(f"Navigating to ID {item_id}  {idx} of {total}")

                    page.goto(target_url, wait_until="domcontentloaded")
                    page.wait_for_load_state("networkidle")

                    if TARGET_PAGE_READY_SELECTOR.strip():
                        self._log(f"Waiting for target page ready selector {TARGET_PAGE_READY_SELECTOR}")
                        page.wait_for_selector(TARGET_PAGE_READY_SELECTOR)
                    else:
                        self._log("No TARGET_PAGE_READY_SELECTOR provided. Using networkidle plus extra wait only.")

                    if EXTRA_RENDER_WAIT_MS > 0:
                        self._log(f"Waiting extra {EXTRA_RENDER_WAIT_MS} ms for final rendering")
                        page.wait_for_timeout(EXTRA_RENDER_WAIT_MS)

                    self._log(f"Saving PDF for ID {item_id}")
                    self.set_status(f"Saving PDF for ID {item_id}  {idx} of {total}")

                    # Use Chrome DevTools Protocol printToPDF so we can keep browser visible
                    cdp = context.new_cdp_session(page)
                    pdf_data = cdp.send(
                        "Page.printToPDF",
                        {
                            "printBackground": PDF_PRINT_BACKGROUND,
                            "paperWidth": 8.27 if PDF_FORMAT.upper() == "A4" else 8.5,
                            "paperHeight": 11.69 if PDF_FORMAT.upper() == "A4" else 11.0,
                            "marginTop": 0.4,
                            "marginBottom": 0.4,
                            "marginLeft": 0.4,
                            "marginRight": 0.4,
                            "preferCSSPageSize": True
                        }
                    )

                    import base64
                    pdf_bytes = base64.b64decode(pdf_data["data"])
                    with open(pdf_path, "wb") as f:
                        f.write(pdf_bytes)

                    self._log(f"PDF saved to {pdf_path}")
                    self.set_status(f"Completed ID {item_id}  {idx} of {total}")

                self._log("")
                self._log("All IDs processed successfully")
                self.set_status("All downloads completed")

                context.close()
                browser.close()

            self.after(0, lambda: messagebox.showinfo("Success", "All PDFs were downloaded successfully."))
        except Exception as e:
            err = str(e)
            tb = traceback.format_exc()
            self._log("ERROR OCCURRED")
            self._log(err)
            self._log(tb)
            self.set_status("Error occurred")
            self.after(0, lambda: messagebox.showerror("Error", err))
        finally:
            self.after(0, self.finish_run)

# ==========================================================
# ENTRY POINT
# ==========================================================
if __name__ == "__main__":
    app = PdfBatchDownloaderApp()
    app.mainloop()
