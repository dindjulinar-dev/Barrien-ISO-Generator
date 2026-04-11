import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import subprocess
import threading
import os
import shutil
import json
import xml.dom.minidom
import webbrowser
import ctypes
import sys

# ─────────────────────────────────────────
#  AUTO-ÉLÉVATION UAC (admin requis pour DISM)
# ─────────────────────────────────────────
def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

def elevate():
    """Relance le script en tant qu'administrateur via UAC."""
    ctypes.windll.shell32.ShellExecuteW(
        None, "runas", sys.executable, " ".join(sys.argv), None, 1)
    sys.exit(0)

if not is_admin():
    elevate()

# ─────────────────────────────────────────
#  THÈMES
# ─────────────────────────────────────────
# Thème fixe sombre
THEMES = {
    "Sombre": {
        "bg":        "#0d0d1a",
        "bg2":       "#16213e",
        "bg3":       "#1a1a2e",
        "accent":    "#00d4ff",
        "accent2":   "#7b2fff",
        "fg":        "#e2e2f0",
        "fg2":       "#888899",
        "success":   "#00e676",
        "warning":   "#ffab40",
        "danger":    "#ff5252",
        "border":    "#2a2a4a",
        "btn_fg":    "#0d0d1a",
        "entry_bg":  "#0d0d1a",
        "select":    "#7b2fff",
    },
}



# Config persistante
CONFIG_FILE = os.path.join(os.path.expanduser("~"), ".barrien_config.json")

def load_config():
    try:
        with open(CONFIG_FILE) as f:
            return json.load(f)
    except:
        return {}

def save_config(data):
    try:
        with open(CONFIG_FILE, "w") as f:
            json.dump(data, f, indent=2)
    except:
        pass

config = load_config()
CURRENT_THEME = "Sombre"


# ─────────────────────────────────────────
#  FENÊTRE PRINCIPALE
# ─────────────────────────────────────────
root = tk.Tk()
root.title("Barrien ISO Generator")
root.geometry("1000x720")
root.minsize(900, 650)

T = THEMES[config.get("theme", "Sombre")]

# ─── Polices ───
import tkinter.font as tkfont
FONT_TITLE  = ("Consolas", 13, "bold")
FONT_BODY   = ("Consolas", 11)
FONT_SMALL  = ("Consolas", 10)
FONT_MONO   = ("Consolas", 10)
FONT_LABEL  = ("Consolas", 11, "bold")
FONT_BIG    = ("Consolas", 20, "bold")

# ─────────────────────────────────────────
#  HELPERS UI
# ─────────────────────────────────────────
def t(key):
    return THEMES[CURRENT_THEME][key]

def styled_frame(parent, **kw):
    return tk.Frame(parent, bg=t("bg"), **kw)

def styled_label(parent, text, size=11, bold=False, color=None, **kw):
    w = (bold and "bold") or "normal"
    f = ("Consolas", size, w) if bold else ("Consolas", size)
    return tk.Label(parent, text=text, font=f,
                    fg=color or t("fg"), bg=t("bg"), **kw)

def styled_entry(parent, textvariable=None, width=30, **kw):
    e = tk.Entry(parent, textvariable=textvariable, width=width,
                 font=FONT_BODY, bg=t("entry_bg"), fg=t("fg"),
                 insertbackground=t("accent"), relief="flat",
                 highlightthickness=1, highlightbackground=t("border"),
                 highlightcolor=t("accent"), **kw)
    return e

def styled_btn(parent, text, command, color=None, small=False, **kw):
    bg = color or t("accent")
    fg = t("btn_fg")
    f  = FONT_SMALL if small else FONT_BODY
    b = tk.Button(parent, text=text, command=command,
                  font=f, bg=bg, fg=fg,
                  activebackground=t("accent2"), activeforeground=fg,
                  relief="flat", cursor="hand2",
                  padx=14, pady=6, **kw)
    return b

def browse_folder(var):
    d = filedialog.askdirectory()
    if d:
        var.set(d)

def browse_file(var, ext=None):
    ft = [("Tous", "*.*")]
    if ext == "xml":
        ft = [("XML", "*.xml")]
    elif ext == "cmd":
        ft = [("CMD", "*.cmd;*.bat")]
    f = filedialog.askopenfilename(filetypes=ft)
    if f:
        var.set(f)

# ─────────────────────────────────────────
#  LAYOUT PRINCIPAL
# ─────────────────────────────────────────
root.configure(bg=t("bg"))

# Header
header = tk.Frame(root, bg=t("bg2"), pady=12)
header.pack(fill="x")

tk.Label(header, text="▣ BARRIEN ISO GENERATOR",
         font=("Consolas", 16, "bold"),
         fg=t("accent"), bg=t("bg2")).pack(side="left", padx=20)

tk.Label(header, text="v2.0.0",
         font=FONT_SMALL, fg=t("fg2"), bg=t("bg2")).pack(side="left")

# Séparateur accent
sep = tk.Frame(root, bg=t("accent"), height=2)
sep.pack(fill="x")

# Notebook (onglets)
style = ttk.Style()
style.theme_use("default")
style.configure("TNotebook",
                background=t("bg3"), borderwidth=0, tabmargins=0)
style.configure("TNotebook.Tab",
                background=t("bg2"), foreground=t("fg2"),
                font=FONT_BODY, padding=[16, 8],
                borderwidth=0)
style.map("TNotebook.Tab",
          background=[("selected", t("bg")), ("active", t("bg3"))],
          foreground=[("selected", t("accent")), ("active", t("fg"))])

notebook = ttk.Notebook(root)
notebook.pack(fill="both", expand=True, padx=0, pady=0)

# ─────────────────────────────────────────
#  ONGLET 1 — GÉNÉRATEUR ISO
# ─────────────────────────────────────────
tab_iso = tk.Frame(notebook, bg=t("bg"))
notebook.add(tab_iso, text="  ISO WinPE  ")

# Scrollable
canvas_iso = tk.Canvas(tab_iso, bg=t("bg"), highlightthickness=0)
scroll_iso  = tk.Scrollbar(tab_iso, orient="vertical", command=canvas_iso.yview)
canvas_iso.configure(yscrollcommand=scroll_iso.set)
scroll_iso.pack(side="right", fill="y")
canvas_iso.pack(side="left", fill="both", expand=True)
inner_iso = tk.Frame(canvas_iso, bg=t("bg"))
canvas_iso.create_window((0,0), window=inner_iso, anchor="nw")
inner_iso.bind("<Configure>", lambda e: canvas_iso.configure(
    scrollregion=canvas_iso.bbox("all")))

P = inner_iso  # alias

def section(parent, title):
    f = tk.Frame(parent, bg=t("bg2"),
                 highlightthickness=1, highlightbackground=t("border"))
    f.pack(fill="x", padx=20, pady=(12, 0))
    tk.Frame(f, bg=t("accent"), height=2).pack(fill="x")
    tk.Label(f, text=f"  {title}", font=FONT_LABEL,
             fg=t("accent"), bg=t("bg2"), anchor="w").pack(fill="x", pady=6)
    body = tk.Frame(f, bg=t("bg2"))
    body.pack(fill="x", padx=12, pady=(0, 12))
    return body

def file_row(parent, label, var, mode="folder", ext=None, row=0):
    tk.Label(parent, text=label, font=FONT_BODY,
             fg=t("fg2"), bg=t("bg2"), width=22, anchor="w").grid(
        row=row, column=0, padx=(0,8), pady=4, sticky="w")
    e = tk.Entry(parent, textvariable=var, font=FONT_BODY,
                 bg=t("entry_bg"), fg=t("fg"),
                 insertbackground=t("accent"), relief="flat",
                 highlightthickness=1, highlightbackground=t("border"),
                 highlightcolor=t("accent"))
    e.grid(row=row, column=1, sticky="ew", pady=4)
    parent.columnconfigure(1, weight=1)
    cmd = (lambda v=var: browse_folder(v)) if mode == "folder" \
          else (lambda v=var, ex=ext: browse_file(v, ex))
    tk.Button(parent, text="Parcourir…", command=cmd,
              font=FONT_SMALL, bg=t("bg3"), fg=t("fg"),
              activebackground=t("border"), relief="flat",
              cursor="hand2", padx=8, pady=3).grid(
        row=row, column=2, padx=(8,0), pady=4)

# Variables ISO
v_iso_src      = tk.StringVar(value=config.get("iso_src", ""))
v_startnet     = tk.StringVar(value=config.get("startnet", ""))
v_install_cmd  = tk.StringVar(value=config.get("install_cmd", ""))
v_diskpart_cmd = tk.StringVar(value=config.get("diskpart_cmd", ""))
v_xml          = tk.StringVar(value=config.get("xml_path", ""))
v_bat          = tk.StringVar(value=config.get("bat_path", ""))
v_output       = tk.StringVar(value=config.get("output", "C:\\winpe64\\WinPE.iso"))
v_arch         = tk.StringVar(value=config.get("arch", "amd64"))
v_winpe_base   = tk.StringVar(value=config.get("winpe_base", "C:\\winpe64"))

# Section — Architecture
s1 = section(P, "Architecture & chemins")
tk.Label(s1, text="Architecture :", font=FONT_BODY,
         fg=t("fg2"), bg=t("bg2")).grid(row=0, column=0, sticky="w", pady=4)
arch_cb = ttk.Combobox(s1, textvariable=v_arch,
                        values=["amd64", "x86", "arm64"], state="readonly", width=12)
arch_cb.grid(row=0, column=1, sticky="w", pady=4)

tk.Label(s1, text="Dossier WinPE :", font=FONT_BODY,
         fg=t("fg2"), bg=t("bg2"), width=22, anchor="w").grid(
    row=1, column=0, sticky="w", pady=4)
tk.Entry(s1, textvariable=v_winpe_base, font=FONT_BODY,
         bg=t("entry_bg"), fg=t("fg"), insertbackground=t("accent"),
         relief="flat", highlightthickness=1,
         highlightbackground=t("border")).grid(row=1, column=1, sticky="ew", pady=4)
s1.columnconfigure(1, weight=1)

# Section — Fichiers sources
s2 = section(P, "Fichiers sources")
file_row(s2, "ISO Windows extrait :", v_iso_src, "folder", row=0)
file_row(s2, "startnet.cmd :",        v_startnet, "file", "cmd", row=1)
file_row(s2, "install.cmd :",         v_install_cmd, "file", "cmd", row=2)
file_row(s2, "diskpart.cmd :",        v_diskpart_cmd, "file", "cmd", row=3)
file_row(s2, "autounattend.xml :",    v_xml, "file", "xml", row=4)
file_row(s2, "Barrien ISO Gen. .bat :", v_bat, "file", "cmd", row=5)

# Section — Sortie
s3 = section(P, "Sortie")
tk.Label(s3, text="Chemin ISO final :", font=FONT_BODY,
         fg=t("fg2"), bg=t("bg2"), width=22, anchor="w").grid(
    row=0, column=0, sticky="w", pady=4)
tk.Entry(s3, textvariable=v_output, font=FONT_BODY,
         bg=t("entry_bg"), fg=t("fg"), insertbackground=t("accent"),
         relief="flat", highlightthickness=1,
         highlightbackground=t("border")).grid(row=0, column=1, sticky="ew", pady=4)
s3.columnconfigure(1, weight=1)

# Console logs
s4 = section(P, "Journal de création")
log_box = scrolledtext.ScrolledText(
    s4, font=FONT_MONO, bg="#000010", fg="#00ff88",
    insertbackground="#00ff88", relief="flat", height=12,
    state="disabled")
log_box.pack(fill="x")

def log(msg, color=None):
    log_box.configure(state="normal")
    tag = color or "normal"
    log_box.insert("end", msg + "\n", tag)
    log_box.tag_configure("ok",   foreground="#00e676")
    log_box.tag_configure("err",  foreground="#ff5252")
    log_box.tag_configure("warn", foreground="#ffab40")
    log_box.tag_configure("info", foreground="#00d4ff")
    log_box.see("end")
    log_box.configure(state="disabled")

def clear_log():
    log_box.configure(state="normal")
    log_box.delete("1.0", "end")
    log_box.configure(state="disabled")

# Barre de progression
prog_frame = tk.Frame(P, bg=t("bg"))
prog_frame.pack(fill="x", padx=20, pady=(8, 0))
progress = ttk.Progressbar(prog_frame, mode="determinate", maximum=10)
progress.pack(fill="x")
style.configure("TProgressbar", troughcolor=t("bg2"),
                background=t("accent"), thickness=6)

lbl_status = tk.Label(prog_frame, text="Prêt", font=FONT_SMALL,
                       fg=t("fg2"), bg=t("bg"))
lbl_status.pack(anchor="w", pady=2)

# Boutons actions ISO
btn_frame = tk.Frame(P, bg=t("bg"))
btn_frame.pack(fill="x", padx=20, pady=16)

def set_status(msg, step=0):
    lbl_status.config(text=msg)
    progress["value"] = step
    root.update_idletasks()

def run_cmd(cmd, shell=True):
    """Lance une commande et stream les logs.
    Prefixe automatiquement cmd /c pour les .cmd/.bat."""
    if isinstance(cmd, str) and any(x in cmd.lower() for x in [".cmd", ".bat"]):
        cmd = f'cmd /c {cmd}'
    proc = subprocess.Popen(cmd, shell=shell,
                            stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT,
                            text=True, encoding="cp850", errors="replace")
    for line in proc.stdout:
        line = line.rstrip()
        if line:
            if "erreur" in line.lower() or "error" in line.lower():
                log(line, "err")
            elif "ok" in line.lower() or "succes" in line.lower():
                log(line, "ok")
            else:
                log(line)
    proc.wait()
    return proc.returncode

def save_current_config():
    save_config({
        "theme":       CURRENT_THEME,
        "iso_src":     v_iso_src.get(),
        "startnet":    v_startnet.get(),
        "install_cmd": v_install_cmd.get(),
        "diskpart_cmd":v_diskpart_cmd.get(),
        "xml_path":    v_xml.get(),
        "bat_path":    v_bat.get(),
        "output":      v_output.get(),
        "arch":        v_arch.get(),
        "winpe_base":  v_winpe_base.get(),
    })

def build_iso():
    save_current_config()
    clear_log()
    log("═══ BARRIEN ISO GENERATOR ═══", "info")

    arch     = v_arch.get()
    base     = v_winpe_base.get().rstrip("\\")
    iso_src  = v_iso_src.get()
    startnet = v_startnet.get()
    inst     = v_install_cmd.get()
    disk     = v_diskpart_cmd.get()
    xml_p    = v_xml.get()
    bat_p    = v_bat.get()
    out_iso  = v_output.get()

    adk_root = r"C:\Program Files (x86)\Windows Kits\10\Assessment and Deployment Kit"
    adk_path = os.path.join(adk_root, "Deployment Tools")
    winpe_root = os.path.join(adk_root, "Windows Preinstallation Environment")

    # Cherche copype.cmd dans tous les emplacements possibles
    copype_candidates = [
        os.path.join(winpe_root, "copype.cmd"),                  # ← ton cas
        os.path.join(winpe_root, arch, "copype.cmd"),            # anciennes versions
        os.path.join(adk_path, "copype.cmd"),                    # fallback
    ]
    copype_path = next((p for p in copype_candidates if os.path.isfile(p)), None)

    make_media_path = os.path.join(adk_path, "MakeWinPEMedia")

    errors = []
    if not os.path.isdir(adk_path):
        errors.append("ADK introuvable. Installe-le d'abord (onglet ADK).")
    if iso_src and not os.path.isdir(iso_src):
        errors.append(f"Dossier ISO introuvable : {iso_src}")
    if errors:
        for e in errors:
            log("✗ " + e, "err")
        return

    def worker():
        try:
            set_status("Préparation des dossiers…", 1)
            log("\n[1/4] Création des dossiers C:\\SCRIPT et C:\\SCRIPT\\ISO…", "info")
            os.makedirs(r"C:\SCRIPT\ISO", exist_ok=True)
            log("  ✓ Dossiers créés", "ok")

            set_status("Copie des scripts…", 3)
            log("\n[2/4] Copie des fichiers scripts…", "info")
            for label, src in [("startnet.cmd", startnet),
                                ("install.cmd",  inst),
                                ("diskpart.cmd", disk)]:
                if src and os.path.isfile(src):
                    dst = os.path.join(r"C:\SCRIPT", label)
                    shutil.copy2(src, dst)
                    log(f"  ✓ {label} → C:\\SCRIPT\\{label}", "ok")
                elif src:
                    log(f"  ⚠ {label} introuvable : {src}", "warn")
                else:
                    log(f"  ⚠ {label} non fourni, ignoré", "warn")

            # Copie autounattend.xml dans C:\SCRIPT
            if xml_p and os.path.isfile(xml_p):
                dst_xml = r"C:\SCRIPT\autounattend.xml"
                # Si la source EST déjà C:\SCRIPT\autounattend.xml, pas besoin de copier
                if os.path.abspath(xml_p) != os.path.abspath(dst_xml):
                    shutil.copy2(xml_p, dst_xml)
                log("  ✓ autounattend.xml → C:\\SCRIPT\\autounattend.xml", "ok")

            if iso_src and os.path.isdir(iso_src):
                set_status("Copie ISO Windows…", 5)
                log("\n[3/4] Copie de l'ISO Windows extraite vers C:\\SCRIPT\\ISO…", "info")
                log("  (peut prendre plusieurs minutes selon la taille)", "warn")
                ret = subprocess.call(
                    f'xcopy "{iso_src}\\*" "C:\\SCRIPT\\ISO\\" /E /H /K /Y /Q',
                    shell=True
                )
                if ret == 0:
                    log("  ✓ ISO copiée", "ok")
                else:
                    log("  ⚠ xcopy retourné non-zéro", "warn")
            else:
                log("  ⚠ Pas d'ISO source fournie, ignoré", "warn")

            set_status("Lancement du .bat via Deployment Tools…", 8)
            log("\n[4/4] Lancement de Barrien ISO Generator.bat…", "info")

            # Chemin DandISetEnv
            dite = r"C:\Program Files (x86)\Windows Kits\10\Assessment and Deployment Kit\Deployment Tools\DandISetEnv.bat"

            # .bat à lancer : celui sélectionné par l'utilisateur
            bat = bat_p if bat_p and os.path.isfile(bat_p) else None
            if not bat:
                log("✗ Aucun .bat sélectionné dans les fichiers sources", "err")
                log("  → Sélectionne ton Barrien ISO Generator.bat", "warn")
                return

            if not os.path.isfile(dite):
                log("✗ DandISetEnv.bat introuvable - ADK non installé ?", "err")
                return

            log(f"  .bat : {bat}", "info")
            log(f"  env  : {dite}", "info")

            # Lance cmd en admin avec DandISetEnv puis le .bat
            # On crée un script temporaire pour enchaîner les deux
            tmp_launcher = r"C:\SCRIPT\_launch.bat"
            with open(tmp_launcher, "w") as f:
                f.write(f'@echo off\r\n')
                f.write(f'call "{dite}"\r\n')
                f.write(f'call "{bat}"\r\n')

            proc = subprocess.Popen(
                f'cmd /c "{tmp_launcher}"',
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True, encoding="cp850", errors="replace"
            )
            for line in proc.stdout:
                line = line.rstrip()
                if line:
                    if "erreur" in line.lower() or "error" in line.lower():
                        log(line, "err")
                    elif "réussi" in line.lower() or "success" in line.lower() or "opération" in line.lower():
                        log(line, "ok")
                    else:
                        log(line)
            proc.wait()

            set_status("✓ Terminé !", 10)
            log("\n✓ Processus terminé — vérifier les logs ci-dessus", "ok")
            messagebox.showinfo("Terminé", "Processus terminé !\nVérifiez les logs pour le résultat.")

        except Exception as ex:
            log(f"\n✗ Erreur inattendue : {ex}", "err")
            set_status("Erreur", 0)

    threading.Thread(target=worker, daemon=True).start()

styled_btn(btn_frame, "▶  Générer l'ISO", build_iso).pack(side="left", padx=(0, 10))
styled_btn(btn_frame, "Effacer logs", clear_log,
           color=t("bg2"), small=True).pack(side="left")

# ─────────────────────────────────────────
#  ONGLET 2 — GÉNÉRATEUR XML
# ─────────────────────────────────────────
tab_xml = tk.Frame(notebook, bg=t("bg"))
notebook.add(tab_xml, text="  Fichier XML  ")

xml_canvas = tk.Canvas(tab_xml, bg=t("bg"), highlightthickness=0)
xml_scroll  = tk.Scrollbar(tab_xml, orient="vertical", command=xml_canvas.yview)
xml_canvas.configure(yscrollcommand=xml_scroll.set)
xml_scroll.pack(side="right", fill="y")
xml_canvas.pack(side="left", fill="both", expand=True)
X = tk.Frame(xml_canvas, bg=t("bg"))
xml_canvas.create_window((0,0), window=X, anchor="nw")
X.bind("<Configure>", lambda e: xml_canvas.configure(
    scrollregion=xml_canvas.bbox("all")))

def xsection(title):
    f = tk.Frame(X, bg=t("bg2"),
                 highlightthickness=1, highlightbackground=t("border"))
    f.pack(fill="x", padx=20, pady=(12, 0))
    tk.Frame(f, bg=t("accent2"), height=2).pack(fill="x")
    tk.Label(f, text=f"  {title}", font=FONT_LABEL,
             fg=t("accent2"), bg=t("bg2"), anchor="w").pack(fill="x", pady=6)
    body = tk.Frame(f, bg=t("bg2"))
    body.pack(fill="x", padx=12, pady=(0,12))
    return body

def xrow(parent, label, var, row=0, choices=None, width=25):
    tk.Label(parent, text=label, font=FONT_BODY,
             fg=t("fg2"), bg=t("bg2"), width=26, anchor="w").grid(
        row=row, column=0, pady=4, sticky="w")
    if choices:
        w = ttk.Combobox(parent, textvariable=var,
                          values=choices, state="readonly", width=width)
    else:
        w = tk.Entry(parent, textvariable=var, font=FONT_BODY,
                     bg=t("entry_bg"), fg=t("fg"),
                     insertbackground=t("accent2"), relief="flat",
                     highlightthickness=1, highlightbackground=t("border"),
                     highlightcolor=t("accent2"), width=width)
    w.grid(row=row, column=1, sticky="ew", pady=4)
    parent.columnconfigure(1, weight=1)

# Variables XML
xv_win_edition = tk.StringVar(value="Windows 11 Pro")
xv_product_key = tk.StringVar(value="")
xv_skip_disk   = tk.BooleanVar(value=False)
xv_bitlocker   = tk.BooleanVar(value=False)
xv_disable_updates = tk.BooleanVar(value=False)
xv_disable_defender = tk.BooleanVar(value=False)
xv_wsus_server = tk.StringVar(value="")
xv_script_firstlogon = tk.StringVar(value="")
xv_lang        = tk.StringVar(value="fr-FR")
xv_keyboard    = tk.StringVar(value="040c:0000040c")
xv_timezone    = tk.StringVar(value="Romance Standard Time")
xv_username    = tk.StringVar(value="Administrateur")
xv_password    = tk.StringVar(value="")
xv_org         = tk.StringVar(value="Mon Organisation")
xv_computer    = tk.StringVar(value="PC-BARRIEN")
xv_autologon   = tk.BooleanVar(value=False)
xv_skipwelcome = tk.BooleanVar(value=True)

# AD
xv_ad_join     = tk.BooleanVar(value=False)
xv_ad_domain   = tk.StringVar(value="")
xv_ad_user     = tk.StringVar(value="")
xv_ad_pass     = tk.StringVar(value="")
xv_ad_ou       = tk.StringVar(value="")

# Partitions
xv_disk_style  = tk.StringVar(value="GPT")
xv_c_size      = tk.StringVar(value="0")   # 0 = reste
xv_add_d       = tk.BooleanVar(value=False)
xv_d_size      = tk.StringVar(value="50000")
xv_d_label     = tk.StringVar(value="Données")
xv_add_e       = tk.BooleanVar(value=False)
xv_e_size      = tk.StringVar(value="30000")
xv_e_label     = tk.StringVar(value="Sauvegarde")

# Section Windows Edition & clé
xl0 = xsection("Version Windows & licence")

EDITIONS = [
    "Windows 11 Pro",
    "Windows 11 Entreprise",
    "Windows 10 Pro",
    "Windows 10 Entreprise",
    "Windows Server 2022 Standard",
    "Windows Server 2022 Datacenter",
    "Windows Server 2019 Standard",
    "Windows Server 2016 Standard",
]
xrow(xl0, "Édition Windows :", xv_win_edition, 0, choices=EDITIONS, width=35)

# Clés génériques Microsoft (KMS) par édition
GENERIC_KEYS = {
    "Windows 11 Pro":                    "W269N-WFGWX-YVC9B-4J6C9-T83GX",
    "Windows 11 Entreprise":             "NPPR9-FWDCX-D2C8J-H872K-2YT43",
    "Windows 10 Pro":                    "W269N-WFGWX-YVC9B-4J6C9-T83GX",
    "Windows 10 Entreprise":             "NPPR9-FWDCX-D2C8J-H872K-2YT43",
    "Windows Server 2022 Standard":      "VDYBN-27WPP-V4HQT-9VMD4-VMK7H",
    "Windows Server 2022 Datacenter":    "WX4NM-KYWYW-QJJR4-XV3QB-6VM33",
    "Windows Server 2019 Standard":      "N69G4-B89J2-4G8F4-WWYCC-J464C",
    "Windows Server 2016 Standard":      "WC2BQ-8NRM3-FDDYY-2BFGV-KHKQY",
}

def autofill_key(*a):
    ed = xv_win_edition.get()
    if ed in GENERIC_KEYS:
        xv_product_key.set(GENERIC_KEYS[ed])
xv_win_edition.trace_add("write", autofill_key)
autofill_key()

# Clé produit via xrow + bouton séparé
xrow(xl0, "Clé produit (KMS) :", xv_product_key, 1, width=35)
tk.Button(xl0, text="Remplir auto", font=FONT_SMALL,
          bg=t("accent2"), fg=t("btn_fg"), relief="flat",
          cursor="hand2", padx=8, pady=3,
          command=autofill_key).grid(row=1, column=2, padx=(8,0), pady=4)

# Section langue
xl1 = xsection("Langue & clavier")
xrow(xl1, "Langue :", xv_lang, 0,
     ["fr-FR","en-US","en-GB","de-DE","es-ES","it-IT","nl-NL","pt-PT","zh-CN","ja-JP"])
xrow(xl1, "Layout clavier :", xv_keyboard, 1,
     ["040c:0000040c  (FR-AZERTY)",
      "0409:00000409  (EN-QWERTY US)",
      "0407:00000407  (DE-QWERTZ)",
      "0c0a:0000040a  (ES-ESPAÑOL)",
      "0410:00000410  (IT-ITALIANO)"])
xrow(xl1, "Fuseau horaire :", xv_timezone, 2,
     ["Romance Standard Time","UTC","GMT Standard Time",
      "Central Europe Standard Time","W. Europe Standard Time",
      "Eastern Standard Time","Pacific Standard Time"])

# Section utilisateur
xl2 = xsection("Compte utilisateur")
xrow(xl2, "Nom d'utilisateur :", xv_username, 0)
xrow(xl2, "Mot de passe :", xv_password, 1)
xrow(xl2, "Organisation :", xv_org, 2)
xrow(xl2, "Nom machine :", xv_computer, 3)
tk.Checkbutton(xl2, text="Connexion automatique",
               variable=xv_autologon, font=FONT_BODY,
               fg=t("fg"), bg=t("bg2"),
               selectcolor=t("bg3"), activebackground=t("bg2")).grid(
    row=4, column=0, columnspan=2, sticky="w", pady=4)
tk.Checkbutton(xl2, text="Ignorer l'écran de bienvenue OOBE",
               variable=xv_skipwelcome, font=FONT_BODY,
               fg=t("fg"), bg=t("bg2"),
               selectcolor=t("bg3"), activebackground=t("bg2")).grid(
    row=5, column=0, columnspan=2, sticky="w", pady=4)

# Section Active Directory
xl3 = xsection("Domaine Active Directory")

ad_frame = tk.Frame(xl3, bg=t("bg2"))
ad_frame.pack(fill="x")

ck_ad = tk.Checkbutton(ad_frame, text="Joindre un domaine AD au démarrage",
                        variable=xv_ad_join, font=FONT_LABEL,
                        fg=t("accent2"), bg=t("bg2"),
                        selectcolor=t("bg3"), activebackground=t("bg2"))
ck_ad.pack(anchor="w", pady=(0,8))

ad_fields = tk.Frame(ad_frame, bg=t("bg2"))
ad_fields.pack(fill="x")

def xrow2(parent, label, var, row=0, show=None):
    tk.Label(parent, text=label, font=FONT_BODY,
             fg=t("fg2"), bg=t("bg2"), width=26, anchor="w").grid(
        row=row, column=0, pady=3, sticky="w")
    kw = {}
    if show:
        kw["show"] = show
    e = tk.Entry(parent, textvariable=var, font=FONT_BODY,
                 bg=t("entry_bg"), fg=t("fg"),
                 insertbackground=t("accent2"), relief="flat",
                 highlightthickness=1, highlightbackground=t("border"),
                 highlightcolor=t("accent2"), **kw)
    e.grid(row=row, column=1, sticky="ew", pady=3)
    parent.columnconfigure(1, weight=1)

xrow2(ad_fields, "Domaine (FQDN) :", xv_ad_domain, 0)
xrow2(ad_fields, "Compte de jonction :", xv_ad_user, 1)
xrow2(ad_fields, "Mot de passe :", xv_ad_pass, 2, show="•")
xrow2(ad_fields, "OU cible (DN) :", xv_ad_ou, 3)

def toggle_ad_fields():
    state = "normal" if xv_ad_join.get() else "disabled"
    for w in ad_fields.winfo_children():
        try:
            w.configure(state=state)
        except:
            pass

xv_ad_join.trace_add("write", lambda *a: toggle_ad_fields())
toggle_ad_fields()

# Section déploiement entreprise
xl_deploy = xsection("Options déploiement entreprise")

dep_frame = tk.Frame(xl_deploy, bg=t("bg2"))
dep_frame.pack(fill="x")

tk.Checkbutton(dep_frame, text="Désactiver Windows Update",
               variable=xv_disable_updates, font=FONT_BODY,
               fg=t("fg"), bg=t("bg2"), selectcolor=t("bg3"),
               activebackground=t("bg2")).grid(row=0, column=0, columnspan=3, sticky="w", pady=2)

tk.Checkbutton(dep_frame, text="Désactiver Windows Defender",
               variable=xv_disable_defender, font=FONT_BODY,
               fg=t("fg"), bg=t("bg2"), selectcolor=t("bg3"),
               activebackground=t("bg2")).grid(row=1, column=0, columnspan=3, sticky="w", pady=2)

xrow2(dep_frame, "Serveur WSUS (URL) :", xv_wsus_server, 2)
xrow2(dep_frame, "Script 1er logon (chemin) :", xv_script_firstlogon, 3)
dep_frame.columnconfigure(1, weight=1)

# Section partitions
xl4 = xsection("Partitionnement du disque")

# Checkbox pour désactiver le partitionnement auto
tk.Checkbutton(xl4, text="Ne pas partitionner automatiquement (utiliser diskpart.cmd personnalisé)",
               variable=xv_skip_disk, font=FONT_BODY,
               fg=t("fg"), bg=t("bg2"), selectcolor=t("bg3"),
               activebackground=t("bg2")).pack(anchor="w", pady=(0,8))

pk = tk.Frame(xl4, bg=t("bg2"))
pk.pack(fill="x")

tk.Label(pk, text="Style de partition :", font=FONT_BODY,
         fg=t("fg2"), bg=t("bg2"), width=26, anchor="w").grid(
    row=0, column=0, sticky="w", pady=4)
ttk.Combobox(pk, textvariable=xv_disk_style,
              values=["GPT","MBR"], state="readonly", width=12).grid(
    row=0, column=1, sticky="w", pady=4)

tk.Label(pk, text="Taille C: (MB, 0=max) :", font=FONT_BODY,
         fg=t("fg2"), bg=t("bg2"), width=26, anchor="w").grid(
    row=1, column=0, sticky="w", pady=4)
tk.Entry(pk, textvariable=xv_c_size, font=FONT_BODY,
         bg=t("entry_bg"), fg=t("fg"), insertbackground=t("accent"),
         relief="flat", highlightthickness=1,
         highlightbackground=t("border"), width=12).grid(
    row=1, column=1, sticky="w", pady=4)

# D:
d_frame = tk.Frame(xl4, bg=t("bg2"))
d_frame.pack(fill="x", pady=(8,0))
tk.Checkbutton(d_frame, text="Ajouter un lecteur D:",
               variable=xv_add_d, font=FONT_BODY,
               fg=t("fg"), bg=t("bg2"),
               selectcolor=t("bg3"), activebackground=t("bg2")).pack(anchor="w")
d_opts = tk.Frame(d_frame, bg=t("bg2"))
d_opts.pack(fill="x", padx=20)
xrow2(d_opts, "Taille D: (MB) :", xv_d_size, 0)
xrow2(d_opts, "Étiquette D: :", xv_d_label, 1)

# E:
e_frame = tk.Frame(xl4, bg=t("bg2"))
e_frame.pack(fill="x", pady=(8,0))
tk.Checkbutton(e_frame, text="Ajouter un lecteur E:",
               variable=xv_add_e, font=FONT_BODY,
               fg=t("fg"), bg=t("bg2"),
               selectcolor=t("bg3"), activebackground=t("bg2")).pack(anchor="w")
e_opts = tk.Frame(e_frame, bg=t("bg2"))
e_opts.pack(fill="x", padx=20)
xrow2(e_opts, "Taille E: (MB) :", xv_e_size, 0)
xrow2(e_opts, "Étiquette E: :", xv_e_label, 1)

def toggle_d(*a):
    state = "normal" if xv_add_d.get() else "disabled"
    for w in d_opts.winfo_children():
        try: w.configure(state=state)
        except: pass
def toggle_e(*a):
    state = "normal" if xv_add_e.get() else "disabled"
    for w in e_opts.winfo_children():
        try: w.configure(state=state)
        except: pass

xv_add_d.trace_add("write", toggle_d)
xv_add_e.trace_add("write", toggle_e)
toggle_d(); toggle_e()

# Prévisualisation XML
xl5 = xsection("Prévisualisation & export")
xml_preview = scrolledtext.ScrolledText(
    xl5, font=("Consolas", 9), bg="#000810", fg="#88ccff",
    relief="flat", height=14, state="disabled")
xml_preview.pack(fill="x")

def get_keyboard_code(raw):
    return raw.split()[0] if raw else "040c:0000040c"

def generate_xml():
    lang    = xv_lang.get()
    kb      = get_keyboard_code(xv_keyboard.get())
    tz      = xv_timezone.get()
    user    = xv_username.get() or "Administrateur"
    pwd     = xv_password.get()
    org     = xv_org.get()
    comp    = xv_computer.get()
    autolog = xv_autologon.get()
    skip    = xv_skipwelcome.get()

    ad      = xv_ad_join.get()
    domain  = xv_ad_domain.get()
    ad_user = xv_ad_user.get()
    ad_pass = xv_ad_pass.get()
    ad_ou   = xv_ad_ou.get()

    style   = xv_disk_style.get()
    c_size  = xv_c_size.get()
    add_d   = xv_add_d.get()
    d_size  = xv_d_size.get()
    d_label = xv_d_label.get()
    add_e   = xv_add_e.get()
    e_size  = xv_e_size.get()
    e_label = xv_e_label.get()
    skip_disk   = xv_skip_disk.get()

    win_edition = xv_win_edition.get()
    product_key = xv_product_key.get().strip()
    dis_updates = xv_disable_updates.get()
    dis_defender= xv_disable_defender.get()
    wsus        = xv_wsus_server.get().strip()
    first_logon = xv_script_firstlogon.get().strip()

    # Bloc clé produit
    key_block = f"""
            <component name="Microsoft-Windows-Setup"
                       processorArchitecture="amd64"
                       publicKeyToken="31bf3856ad364e35"
                       language="neutral" versionScope="nonSxS">
                <UserData>
                    <ProductKey>
                        <Key>{product_key}</Key>
                        <WillShowUI>Never</WillShowUI>
                    </ProductKey>
                    <AcceptEula>true</AcceptEula>
                    <Organization>{org}</Organization>
                </UserData>
            </component>""" if product_key else ""

    # Bloc WSUS
    wsus_block = f"""
            <component name="Microsoft-Windows-WindowsUpdateClient"
                       processorArchitecture="amd64"
                       publicKeyToken="31bf3856ad364e35"
                       language="neutral" versionScope="nonSxS">
                <DynamicUpdate><Enable>false</Enable></DynamicUpdate>
            </component>
            <component name="Microsoft-Windows-AU"
                       processorArchitecture="amd64"
                       publicKeyToken="31bf3856ad364e35"
                       language="neutral" versionScope="nonSxS">
                <NoAutoUpdate>1</NoAutoUpdate>
                <UseWUServer>1</UseWUServer>
                <WUServer>{wsus}</WUServer>
                <WUStatusServer>{wsus}</WUStatusServer>
            </component>""" if wsus else ("""
            <component name="Microsoft-Windows-AU"
                       processorArchitecture="amd64"
                       publicKeyToken="31bf3856ad364e35"
                       language="neutral" versionScope="nonSxS">
                <NoAutoUpdate>1</NoAutoUpdate>
            </component>""" if dis_updates else "")

    # Bloc Defender
    defender_block = """
            <component name="Security-Malware-Windows-Defender"
                       processorArchitecture="amd64"
                       publicKeyToken="31bf3856ad364e35"
                       language="neutral" versionScope="nonSxS">
                <DisableAntiSpyware>true</DisableAntiSpyware>
            </component>""" if dis_defender else ""

    # Bloc script premier logon
    firstlogon_block = f"""
            <component name="Microsoft-Windows-Shell-Setup"
                       processorArchitecture="amd64"
                       publicKeyToken="31bf3856ad364e35"
                       language="neutral" versionScope="nonSxS">
                <FirstLogonCommands>
                    <SynchronousCommand wcm:action="add">
                        <Order>1</Order>
                        <CommandLine>{first_logon}</CommandLine>
                        <Description>Script de post-installation</Description>
                    </SynchronousCommand>
                </FirstLogonCommands>
            </component>""" if first_logon else ""

    # Construction partitions diskpart
    if style == "GPT":
        part_cmd = """select disk 0
clean
convert gpt
create partition efi size=100
format quick fs=fat32 label="System"
assign letter=S
create partition msr size=16
"""
    else:
        part_cmd = """select disk 0
clean
convert mbr
create partition primary size=100
format quick fs=fat32 label="System"
assign letter=S
active
"""

    if c_size == "0" or not c_size:
        c_cmd = 'create partition primary\n'
    else:
        c_cmd = f'create partition primary size={c_size}\n'
    c_cmd += 'format quick fs=ntfs label="Windows"\nassign letter=C\n'

    d_cmd = ""
    if add_d:
        d_cmd = f'create partition primary size={d_size}\nformat quick fs=ntfs label="{d_label}"\nassign letter=D\n'
    e_cmd = ""
    if add_e:
        e_cmd = f'create partition primary size={e_size}\nformat quick fs=ntfs label="{e_label}"\nassign letter=E\n'

    full_diskpart = part_cmd + c_cmd + d_cmd + e_cmd

    # Jointure AD
    ad_block = ""
    if ad and domain:
        ou_attr = f' MachineObjectOU="{ad_ou}"' if ad_ou else ""
        ad_block = f"""
            <component name="Microsoft-Windows-UnattendedJoin"
                       processorArchitecture="amd64"
                       publicKeyToken="31bf3856ad364e35"
                       language="neutral" versionScope="nonSxS"
                       xmlns:wcm="http://schemas.microsoft.com/WMIConfig/2002/State">
                <Identification>
                    <Credentials>
                        <Domain>{domain}</Domain>
                        <Password>{ad_pass}</Password>
                        <Username>{ad_user}</Username>
                    </Credentials>
                    <JoinDomain>{domain}</JoinDomain>{f'{chr(10)}                    <MachineObjectOU>{ad_ou}</MachineObjectOU>' if ad_ou else ''}
                </Identification>
            </component>"""

    autolog_block = ""
    if autolog:
        autolog_block = f"""
            <component name="Microsoft-Windows-Shell-Setup"
                       processorArchitecture="amd64"
                       publicKeyToken="31bf3856ad364e35"
                       language="neutral" versionScope="nonSxS"
                       xmlns:wcm="http://schemas.microsoft.com/WMIConfig/2002/State">
                <AutoLogon>
                    <Password><Value>{pwd}</Value><PlainText>true</PlainText></Password>
                    <Enabled>true</Enabled>
                    <Username>{user}</Username>
                </AutoLogon>
            </component>"""

    xml = f"""<?xml version="1.0" encoding="utf-8"?>
<unattend xmlns="urn:schemas-microsoft-com:unattend">

    <!-- ═══ PHASE 1 : WindowsPE ═══ -->
    <!-- Edition : {win_edition} -->
    <settings pass="windowsPE">
        <component name="Microsoft-Windows-International-Core-WinPE"
                   processorArchitecture="amd64"
                   publicKeyToken="31bf3856ad364e35"
                   language="neutral" versionScope="nonSxS"
                   xmlns:wcm="http://schemas.microsoft.com/WMIConfig/2002/State">
            <InputLocale>{kb}</InputLocale>
            <SystemLocale>{lang}</SystemLocale>
            <UILanguage>{lang}</UILanguage>
            <UserLocale>{lang}</UserLocale>
        </component>
        <component name="Microsoft-Windows-Setup"
                   processorArchitecture="amd64"
                   publicKeyToken="31bf3856ad364e35"
                   language="neutral" versionScope="nonSxS"
                   xmlns:wcm="http://schemas.microsoft.com/WMIConfig/2002/State">
            {'<DiskConfiguration>' if not skip_disk else '<!-- Partitionnement manuel via diskpart.cmd'}
                <Disk wcm:action="add">
                    <DiskID>0</DiskID>
                    <WillWipeDisk>true</WillWipeDisk>
                    <CreatePartitions>
                        <!-- Partition EFI/Système -->
                        <CreatePartition wcm:action="add">
                            <Order>1</Order>
                            <Type>{'EFI' if style == 'GPT' else 'Primary'}</Type>
                            <Size>100</Size>
                        </CreatePartition>
                        {'<!-- MSR (GPT uniquement) --><CreatePartition wcm:action="add"><Order>2</Order><Type>MSR</Type><Size>16</Size></CreatePartition>' if style == 'GPT' else ''}
                        <!-- Partition Windows C: -->
                        <CreatePartition wcm:action="add">
                            <Order>{'3' if style == 'GPT' else '2'}</Order>
                            <Type>Primary</Type>
                            {'<Size>' + c_size + '</Size>' if c_size != '0' else '<Extend>true</Extend>'}
                        </CreatePartition>
                        {f'<!-- Partition D: --><CreatePartition wcm:action="add"><Order>{"4" if style=="GPT" else "3"}</Order><Type>Primary</Type><Size>{d_size}</Size></CreatePartition>' if add_d else ''}
                        {f'<!-- Partition E: --><CreatePartition wcm:action="add"><Order>{"5" if style=="GPT" else "4"}</Order><Type>Primary</Type><Size>{e_size}</Size></CreatePartition>' if add_e else ''}
                    </CreatePartitions>
                    <ModifyPartitions>
                        <ModifyPartition wcm:action="add">
                            <Order>1</Order>
                            <PartitionID>1</PartitionID>
                            <Label>System</Label>
                            <Format>FAT32</Format>
                        </ModifyPartition>
                        <ModifyPartition wcm:action="add">
                            <Order>2</Order>
                            <PartitionID>{'3' if style == 'GPT' else '2'}</PartitionID>
                            <Label>Windows</Label>
                            <Format>NTFS</Format>
                            <Letter>C</Letter>
                        </ModifyPartition>
                        {f'<ModifyPartition wcm:action="add"><Order>3</Order><PartitionID>{"4" if style=="GPT" else "3"}</PartitionID><Label>{d_label}</Label><Format>NTFS</Format><Letter>D</Letter></ModifyPartition>' if add_d else ''}
                        {f'<ModifyPartition wcm:action="add"><Order>4</Order><PartitionID>{"5" if style=="GPT" else "4"}</PartitionID><Label>{e_label}</Label><Format>NTFS</Format><Letter>E</Letter></ModifyPartition>' if add_e else ''}
                    </ModifyPartitions>
                </Disk>
            {'</DiskConfiguration>' if not skip_disk else '-->'}
            <ImageInstall>
                <OSImage>
                    <InstallFrom>
                        <MetaData wcm:action="add">
                            <Key>/IMAGE/INDEX</Key>
                            <Value>1</Value>
                        </MetaData>
                    </InstallFrom>
                    <InstallTo>
                        <DiskID>0</DiskID>
                        <PartitionID>{'3' if style == 'GPT' else '2'}</PartitionID>
                    </InstallTo>
                </OSImage>
            </ImageInstall>
            <UserData>
                <AcceptEula>true</AcceptEula>
                <Organization>{org}</Organization>
            </UserData>
        </component>
    </settings>

    <!-- ═══ PHASE 1b : Clé produit ═══ -->{key_block}

    <!-- ═══ PHASE 2 : Spécialisations ═══ -->
    <settings pass="specialize">
        <component name="Microsoft-Windows-Shell-Setup"
                   processorArchitecture="amd64"
                   publicKeyToken="31bf3856ad364e35"
                   language="neutral" versionScope="nonSxS"
                   xmlns:wcm="http://schemas.microsoft.com/WMIConfig/2002/State">
            <ComputerName>{comp}</ComputerName>
            <TimeZone>{tz}</TimeZone>
            <RegisteredOrganization>{org}</RegisteredOrganization>
        </component>
        <component name="Microsoft-Windows-International-Core"
                   processorArchitecture="amd64"
                   publicKeyToken="31bf3856ad364e35"
                   language="neutral" versionScope="nonSxS"
                   xmlns:wcm="http://schemas.microsoft.com/WMIConfig/2002/State">
            <InputLocale>{kb}</InputLocale>
            <SystemLocale>{lang}</SystemLocale>
            <UILanguage>{lang}</UILanguage>
            <UserLocale>{lang}</UserLocale>
        </component>{ad_block}
        {wsus_block}{defender_block}
    </settings>

    <!-- ═══ PHASE 3 : OOBE ═══ -->
    <settings pass="oobeSystem">
        <component name="Microsoft-Windows-Shell-Setup"
                   processorArchitecture="amd64"
                   publicKeyToken="31bf3856ad364e35"
                   language="neutral" versionScope="nonSxS"
                   xmlns:wcm="http://schemas.microsoft.com/WMIConfig/2002/State">
            <UserAccounts>
                <LocalAccounts>
                    <LocalAccount wcm:action="add">
                        <Name>{user}</Name>
                        <Group>Administrators</Group>
                        <Password>
                            <Value>{pwd}</Value>
                            <PlainText>true</PlainText>
                        </Password>
                    </LocalAccount>
                </LocalAccounts>
            </UserAccounts>
            {'<OOBE><HideEULAPage>true</HideEULAPage><HideLocalAccountScreen>true</HideLocalAccountScreen><HideOEMRegistrationScreen>true</HideOEMRegistrationScreen><HideOnlineAccountScreens>true</HideOnlineAccountScreens><HideWirelessSetupInOOBE>true</HideWirelessSetupInOOBE><NetworkLocation>Work</NetworkLocation><SkipMachineOOBE>true</SkipMachineOOBE><SkipUserOOBE>true</SkipUserOOBE></OOBE>' if skip else ''}
        </component>{autolog_block}
    </settings>

        {firstlogon_block}
</unattend>"""

    return xml

def preview_xml():
    xml = generate_xml()
    xml_preview.configure(state="normal")
    xml_preview.delete("1.0", "end")
    xml_preview.insert("1.0", xml)
    xml_preview.configure(state="disabled")

def export_xml():
    xml = generate_xml()
    path = filedialog.asksaveasfilename(
        defaultextension=".xml",
        filetypes=[("XML", "*.xml")],
        initialfile="autounattend.xml")
    if path:
        with open(path, "w", encoding="utf-8") as f:
            f.write(xml)
        v_xml.set(path)   # injecte dans l'onglet ISO
        messagebox.showinfo("Succès",
                            f"XML exporté :\n{path}\n\nChemin injecté dans l'onglet ISO !")

xml_btn_frame = tk.Frame(X, bg=t("bg"))
xml_btn_frame.pack(fill="x", padx=20, pady=16)
styled_btn(xml_btn_frame, "Prévisualiser", preview_xml,
           color=t("bg2")).pack(side="left", padx=(0,10))
styled_btn(xml_btn_frame, "Exporter autounattend.xml", export_xml).pack(side="left")

# ─────────────────────────────────────────
#  ONGLET 3 — ADK / WinPE
# ─────────────────────────────────────────
tab_adk = tk.Frame(notebook, bg=t("bg"))
notebook.add(tab_adk, text="  ADK & WinPE  ")

A = tk.Frame(tab_adk, bg=t("bg"))
A.pack(fill="both", expand=True)

def asection(title):
    f = tk.Frame(A, bg=t("bg2"),
                 highlightthickness=1, highlightbackground=t("border"))
    f.pack(fill="x", padx=20, pady=(12,0))
    tk.Frame(f, bg=t("success"), height=2).pack(fill="x")
    tk.Label(f, text=f"  {title}", font=FONT_LABEL,
             fg=t("success"), bg=t("bg2"), anchor="w").pack(fill="x", pady=6)
    body = tk.Frame(f, bg=t("bg2"))
    body.pack(fill="x", padx=12, pady=(0,12))
    return body

# Détection ADK
def check_adk():
    path = r"C:\Program Files (x86)\Windows Kits\10\Assessment and Deployment Kit"
    if os.path.isdir(path):
        adk_status.config(text="✓ ADK détecté", fg=t("success"))
    else:
        adk_status.config(text="✗ ADK non trouvé", fg=t("danger"))
    path_pe = r"C:\Program Files (x86)\Windows Kits\10\Assessment and Deployment Kit\Windows Preinstallation Environment"
    if os.path.isdir(path_pe):
        pe_status.config(text="✓ WinPE Add-on détecté", fg=t("success"))
    else:
        pe_status.config(text="✗ WinPE Add-on non trouvé", fg=t("danger"))

a1 = asection("Windows ADK")
adk_status = tk.Label(a1, text="(non vérifié)", font=FONT_BODY,
                       fg=t("fg2"), bg=t("bg2"))
adk_status.grid(row=0, column=0, sticky="w", pady=4)
tk.Button(a1, text="Vérifier installation", font=FONT_SMALL,
          bg=t("bg3"), fg=t("fg"), relief="flat", cursor="hand2",
          padx=8, pady=3, command=check_adk).grid(
    row=0, column=1, padx=8, pady=4)

# Versions ADK
v_adk_ver = tk.StringVar(value="Windows ADK pour Windows 11 (10.1.26100)")
adk_versions = [
    "Windows ADK pour Windows 11 (10.1.26100)",
    "Windows ADK pour Windows 11 22H2 (10.1.22621)",
    "Windows ADK pour Windows 10 (10.1.19041)",
    "Windows ADK pour Windows 10 1903 (10.1.18362)",
]

tk.Label(a1, text="Version à télécharger :", font=FONT_BODY,
         fg=t("fg2"), bg=t("bg2")).grid(row=1, column=0, sticky="w", pady=4)
ttk.Combobox(a1, textvariable=v_adk_ver, values=adk_versions,
              state="readonly", width=50).grid(
    row=1, column=1, sticky="w", pady=4, padx=8)

ADK_URLS = {
    "Windows ADK pour Windows 11 (10.1.26100)":
        "https://go.microsoft.com/fwlink/?linkid=2271337",
    "Windows ADK pour Windows 11 22H2 (10.1.22621)":
        "https://go.microsoft.com/fwlink/?linkid=2196127",
    "Windows ADK pour Windows 10 (10.1.19041)":
        "https://go.microsoft.com/fwlink/?linkid=2120254",
    "Windows ADK pour Windows 10 1903 (10.1.18362)":
        "https://go.microsoft.com/fwlink/?linkid=2086042",
}
PE_URLS = {
    "Windows ADK pour Windows 11 (10.1.26100)":
        "https://go.microsoft.com/fwlink/?linkid=2271338",
    "Windows ADK pour Windows 11 22H2 (10.1.22621)":
        "https://go.microsoft.com/fwlink/?linkid=2196224",
    "Windows ADK pour Windows 10 (10.1.19041)":
        "https://go.microsoft.com/fwlink/?linkid=2120253",
    "Windows ADK pour Windows 10 1903 (10.1.18362)":
        "https://go.microsoft.com/fwlink/?linkid=2087112",
}

def download_adk():
    url = ADK_URLS.get(v_adk_ver.get())
    if url:
        webbrowser.open(url)
        log_adk(f"Téléchargement ADK lancé dans le navigateur…", "ok")

def download_pe():
    url = PE_URLS.get(v_adk_ver.get())
    if url:
        webbrowser.open(url)
        log_adk(f"Téléchargement WinPE Add-on lancé dans le navigateur…", "ok")

tk.Button(a1, text="⬇  Télécharger ADK", font=FONT_BODY,
          bg=t("accent"), fg=t("btn_fg"), relief="flat",
          cursor="hand2", padx=12, pady=6,
          command=download_adk).grid(row=2, column=0, pady=8, sticky="w")

# WinPE addon
a2 = asection("WinPE Add-on")
pe_status = tk.Label(a2, text="(non vérifié)", font=FONT_BODY,
                      fg=t("fg2"), bg=t("bg2"))
pe_status.grid(row=0, column=0, sticky="w", pady=4)

v_pe_ver = tk.StringVar(value="Windows ADK pour Windows 11 (10.1.26100)")
ttk.Combobox(a2, textvariable=v_pe_ver, values=adk_versions,
              state="readonly", width=50).grid(
    row=1, column=1, sticky="w", pady=4, padx=8)
tk.Label(a2, text="Version WinPE :", font=FONT_BODY,
         fg=t("fg2"), bg=t("bg2")).grid(row=1, column=0, sticky="w")

tk.Button(a2, text="⬇  Télécharger WinPE Add-on", font=FONT_BODY,
          bg=t("accent"), fg=t("btn_fg"), relief="flat",
          cursor="hand2", padx=12, pady=6,
          command=download_pe).grid(row=2, column=0, pady=8, sticky="w")

# Guide rapide
a3 = asection("Guide d'installation rapide")
guide_txt = """1. Télécharger ADK → cliquer "⬇ Télécharger ADK"
2. Lancer adksetup.exe → choisir "Deployment Tools" uniquement
3. Télécharger WinPE Add-on → cliquer "⬇ Télécharger WinPE Add-on"
4. Lancer adkwinpesetup.exe → installer
5. Cliquer "Vérifier installation" pour confirmer
6. Aller dans l'onglet "ISO WinPE" et générer votre ISO !"""
tk.Label(a3, text=guide_txt, font=FONT_BODY,
         fg=t("fg"), bg=t("bg2"), justify="left",
         anchor="w").pack(fill="x")

# Log ADK
a4 = asection("Journal ADK")
log_adk_box = scrolledtext.ScrolledText(
    a4, font=FONT_MONO, bg="#000010", fg="#00ff88",
    relief="flat", height=6, state="disabled")
log_adk_box.pack(fill="x")

def log_adk(msg, color="normal"):
    log_adk_box.configure(state="normal")
    log_adk_box.insert("end", msg + "\n", color)
    log_adk_box.tag_configure("ok",  foreground="#00e676")
    log_adk_box.tag_configure("err", foreground="#ff5252")
    log_adk_box.see("end")
    log_adk_box.configure(state="disabled")

# ─────────────────────────────────────────
#  ONGLET 4 — PARAMÈTRES (THÈME)
# ─────────────────────────────────────────
# Onglet paramètres supprimé


# ─────────────────────────────────────────
#  LANCEMENT
# ─────────────────────────────────────────
check_adk()
root.mainloop()