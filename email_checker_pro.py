import asyncio
import dns.resolver
import smtplib
import socket
import re
import json
import os
import sys

# --- CONFIGURATION & DATA ---
sys.dont_write_bytecode = True

DISPOSABLE_DOMAINS = {
    "mailinator.com", "guerrillamail.com", "tempmail.com", "10minutemail.com",
    "throwam.com", "yopmail.com", "sharklasers.com", "guerrillamailblock.com",
    "grr.la", "guerrillamail.info", "spam4.me", "trashmail.com", "trashmail.me",
    "dispostable.com", "fakeinbox.com", "maildrop.cc", "mailnull.com",
    "spamgourmet.com", "spamgourmet.net", "getairmail.com", "filzmail.com",
    "discard.email", "spamhereplease.com", "binkmail.com", "bobmail.info",
    "chammy.info", "devnullmail.com", "letthemeatspam.com", "objectmail.com",
    "ownmail.net", "pecinan.com", "pepbot.com", "sharedmailbox.org",
    "spamavert.com", "spamevader.com", "tempr.email",
}

BANNER = r"""
  ███████╗███╗   ███╗ █████╗ ██╗██╗      ██████╗██╗  ██╗██╗  ██╗
  ██╔════╝████╗ ████║██╔══██╗██║██║     ██╔════╝██║  ██║██║ ██╔╝
  █████╗  ██╔████╔██║███████║██║██║     ██║     ███████║█████╔╝ 
  ██╔══╝  ██║╚██╔╝██║██╔══██║██║██║     ██║     ██╔══██║██╔═██╗ 
  ███████╗██║ ╚═╝ ██║██║  ██║██║███████╗╚██████╗██║  ██║██║  ██╗
  ╚══════╝╚═╝     ╚═╝╚═╝  ╚═╝╚═╝╚══════╝ ╚═════╝╚═╝  ╚═╝╚═╝  ╚═╝
                     Email Checker Tool v1.0 (All-in-One)
"""

class Color:
    GREEN  = '\033[92m'
    RED    = '\033[91m'
    YELLOW = '\033[93m'
    CYAN   = '\033[96m'
    BOLD   = '\033[1m'
    RESET  = '\033[0m'

# --- HELPERS ---
def color_print(msg: str, color: str):
    print(color + msg + Color.RESET)

def is_valid_format(email: str) -> bool:
    pattern = r'^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))

def show_banner():
    print(Color.CYAN + BANNER + Color.RESET)

def show_menu():
    print(Color.CYAN + "  ┌─────────────────────────────────────┐")
    print("  │           MAIN MENU                 │")
    print("  ├─────────────────────────────────────┤")
    print(f"  │  {Color.BOLD}1{Color.CYAN}  →  Check a single email          │")
    print(f"  │  {Color.BOLD}2{Color.CYAN}  →  Check multiple emails         │")
    print(f"  │  {Color.BOLD}3{Color.CYAN}  →  Check emails from a file      │")
    print(f"  │  {Color.BOLD}4{Color.CYAN}  →  Export results to JSON        │")
    print(f"  │  {Color.BOLD}5{Color.CYAN}  →  Show only valid emails        │")
    print(f"  │  {Color.BOLD}6{Color.CYAN}  →  Help                         │")
    print(f"  │  {Color.BOLD}0{Color.CYAN}  →  Exit                         │")
    print("  └─────────────────────────────────────┘" + Color.RESET)

def show_help():
    print(f"\n{Color.BOLD}  HOW IT WORKS{Color.RESET}")
    print("  " + "─" * 41)
    print(f"  {Color.BOLD}[1] Format:{Color.RESET} Basic regex structure check.")
    print(f"  {Color.BOLD}[2] MX Record:{Color.RESET} Verifies DNS records exist.")
    print(f"  {Color.BOLD}[3] Disposable:{Color.RESET} Checks against a temp-mail blacklist.")
    print(f"  {Color.BOLD}[4] SMTP Probe:{Color.RESET} Live handshake with the mail server.")
    print("  " + "─" * 41 + "\n")

# --- CORE CHECKER LOGIC ---
async def check_email(email: str) -> dict:
    fmt = is_valid_format(email)
    domain = email.split('@')[-1].lower() if '@' in email else ""
    disposable = domain in DISPOSABLE_DOMAINS
    mx, smtp = False, False

    if fmt:
        try:
            loop = asyncio.get_event_loop()
            # MX Check
            records = await loop.run_in_executor(None, lambda: dns.resolver.resolve(domain, 'MX'))
            mx = len(records) > 0
            
            # SMTP Check
            if mx:
                mx_host = str(sorted(records, key=lambda r: r.preference)[0].exchange)
                def smtp_probe():
                    try:
                        with smtplib.SMTP(timeout=5) as s:
                            s.connect(mx_host, 25)
                            s.helo(socket.gethostname())
                            s.mail('probe@example.com')
                            code, _ = s.rcpt(email)
                            return code in (250, 251)
                    except: return False
                smtp = await loop.run_in_executor(None, smtp_probe)
        except: pass

    likely_valid = fmt and mx and not disposable
    return {
        'email': email, 'format': fmt, 'mx': mx, 
        'disposable': disposable, 'smtp': smtp, 'likely_valid': likely_valid
    }

async def run_check_logic(emails: list, only_valid: bool = False):
    color_print(f"\n  Checking {len(emails)} email(s)...\n", Color.CYAN)
    tasks = [check_email(e.strip()) for e in emails if e.strip()]
    results = await asyncio.gather(*tasks)
    
    display_results = [r for r in results if r['likely_valid']] if only_valid else results
    
    for r in display_results:
        print(f"\n  {Color.BOLD}Email : {r['email']}{Color.RESET}")
        print(f"  Format: {'✔ Valid' if r['format'] else '✘ Invalid'}")
        print(f"  MX    : {'✔ Found' if r['mx'] else '✘ Not found'}")
        print(f"  Disp. : {'✘ Disposable' if r['disposable'] else '✔ Clean'}")
        print(f"  Score : {Color.GREEN + '✔ LIKELY VALID' if r['likely_valid'] else Color.RED + '✘ LIKELY INVALID'}{Color.RESET}")
    
    print(f"\n{Color.BOLD}  Summary: {len(results)} total | {sum(1 for r in results if r['likely_valid'])} valid{Color.RESET}\n")
    return results

# --- INTERFACE OPTIONS ---
async def main():
    show_banner()
    while True:
        show_menu()
        choice = input(f"{Color.BOLD}  Select [0-6]: {Color.RESET}").strip()
        
        if choice == '0': break
        elif choice == '6': show_help()
        elif choice in ['1', '2', '4', '5']:
            emails = []
            if choice == '1':
                e = input(f"{Color.CYAN}  Enter email: {Color.RESET}").strip()
                if e: emails.append(e)
            else:
                color_print("  Enter emails (blank line to finish):", Color.YELLOW)
                while True:
                    e = input(f"  > ").strip()
                    if not e: break
                    emails.append(e)
            
            if emails:
                res = await run_check_logic(emails, only_valid=(choice == '5'))
                if choice == '4':
                    out = input(f"{Color.CYAN}  Filename (results.json): {Color.RESET}").strip() or "results.json"
                    with open(out, 'w') as f: json.dump(res, f, indent=2)
                    color_print(f"  [✔] Saved to {out}", Color.GREEN)
        
        elif choice == '3':
            path = input(f"{Color.CYAN}  File path: {Color.RESET}").strip()
            if os.path.isfile(path):
                with open(path, 'r') as f: await run_check_logic(f.readlines())
            else: color_print("  [!] File not found.", Color.RED)
        
        input(f"{Color.YELLOW}  Press Enter...{Color.RESET}")

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass