//! Installateur autonome d'EVANA : Python + EVANA embarqués, aucune connexion requise.
//! Cette version cible Linux (et macOS, même logique Unix). Windows : à venir.

use eframe::egui::{self, Color32, RichText};
use flate2::read::GzDecoder;
use std::{
    fs,
    path::{Path, PathBuf},
    sync::mpsc,
    thread,
    time::Duration,
};

static PAYLOAD: &[u8] = include_bytes!("../payload/payload.tar.gz");
static VERSION: &str = include_str!("../payload/version.txt");
static ICONE: &[u8] = include_bytes!("../assets/icon-256.png");

const MARQUEUR: &str = ".evana-installe";
const DEBUT: &str = "# >>> EVANA >>>";
const FIN: &str = "# <<< EVANA <<<";

const NUIT: Color32 = Color32::from_rgb(0x01, 0x04, 0x0F);
const MARINE: Color32 = Color32::from_rgb(0x08, 0x1E, 0x44);
const BLEU: Color32 = Color32::from_rgb(0x0A, 0x7B, 0xFF);
const ARGENT: Color32 = Color32::from_rgb(0xCA, 0xDC, 0xEE);
const BLANC: Color32 = Color32::from_rgb(0xF4, 0xF7, 0xFF);

/// Empreinte du contenu embarqué (FNV-1a 64 bits) : deux builds identiques ont la même.
fn build_id() -> String {
    let mut h: u64 = 0xcbf29ce484222325;
    for b in PAYLOAD {
        h ^= *b as u64;
        h = h.wrapping_mul(0x100000001b3);
    }
    format!("{h:016x}")
}

#[derive(Clone, PartialEq)]
enum Etat {
    Absent,
    AJour(String),
    Ancienne(String),
}

fn etat_installation(dir: &Path) -> Etat {
    let t = match fs::read_to_string(dir.join(MARQUEUR)) {
        Ok(t) => t,
        Err(_) => return Etat::Absent,
    };
    let champ = |k: &str| t.lines().find_map(|l| l.strip_prefix(k)).unwrap_or("").trim().to_string();
    let (v, b) = (champ("version="), champ("build="));
    let v = if v.is_empty() { "inconnue".to_string() } else { v };
    if b == build_id() { Etat::AJour(v) } else { Etat::Ancienne(v) }
}

#[derive(Clone)]
struct Opts {
    dir: PathBuf,
    path: bool,
    tests: bool,
}

fn home() -> PathBuf {
    let var = if cfg!(windows) { "USERPROFILE" } else { "HOME" };
    PathBuf::from(std::env::var_os(var).unwrap_or_else(|| ".".into()))
}
fn dir_defaut() -> PathBuf {
    if cfg!(windows) {
        let base = std::env::var_os("LOCALAPPDATA").map(PathBuf::from).unwrap_or_else(|| home().join("AppData/Local"));
        base.join("Programs").join("EVANA")
    } else {
        home().join(".local/share/evana")
    }
}
/// Dossier qui reçoit la commande `evana`.
fn dossier_bin(d: &Path) -> PathBuf {
    if cfg!(windows) { d.join("bin") } else { home().join(".local/bin") }
}
fn nom_lanceur() -> &'static str {
    if cfg!(windows) { "evana.cmd" } else { "evana" }
}
fn e<T: std::fmt::Display>(x: T) -> String {
    x.to_string()
}

// ---------- fichiers de configuration du shell ----------

#[cfg(unix)]
fn fichiers_shell() -> Vec<(PathBuf, bool)> {
    let h = home();
    let shell = std::env::var("SHELL").unwrap_or_default();
    let mut v = vec![(h.join(".profile"), false)];
    for f in [".bashrc", ".zshrc", ".zprofile"] {
        let du_shell = (f == ".zshrc" && shell.ends_with("zsh")) || (f == ".bashrc" && shell.ends_with("bash"));
        if h.join(f).exists() || du_shell {
            v.push((h.join(f), false));
        }
    }
    let fish = h.join(".config/fish");
    if fish.is_dir() {
        v.push((fish.join("config.fish"), true));
    }
    v
}

#[cfg(unix)]
fn retirer_bloc(texte: &str) -> String {
    let mut sortie = Vec::new();
    let mut dedans = false;
    for l in texte.lines() {
        if l.trim() == DEBUT {
            dedans = true;
        } else if l.trim() == FIN {
            dedans = false;
        } else if !dedans {
            sortie.push(l);
        }
    }
    let mut s = sortie.join("\n").trim_end().to_string();
    if !s.is_empty() {
        s.push('\n');
    }
    s
}

#[cfg(unix)]
fn ajouter_path(_d: &Path, log: &dyn Fn(String)) -> Result<(), String> {
    for (f, fish) in fichiers_shell() {
        let ancien = fs::read_to_string(&f).unwrap_or_default();
        let base = retirer_bloc(&ancien);
        let ligne = if fish {
            "fish_add_path $HOME/.local/bin"
        } else {
            "export PATH=\"$HOME/.local/bin:$PATH\""
        };
        let bloc = format!("{DEBUT}\n{ligne}\n{FIN}\n");
        let nouveau = if base.is_empty() { bloc } else { format!("{base}\n{bloc}") };
        if let Some(p) = f.parent() {
            fs::create_dir_all(p).map_err(e)?;
        }
        fs::write(&f, nouveau).map_err(e)?;
        log(format!("PATH : {}", f.display()));
    }
    Ok(())
}

#[cfg(windows)]
mod winpath {
    use super::e;
    use std::path::Path;
    use winreg::{enums::*, types::FromRegValue, RegKey, RegValue};

    fn cle() -> Result<RegKey, String> {
        RegKey::predef(HKEY_CURRENT_USER).open_subkey_with_flags("Environment", KEY_READ | KEY_WRITE).map_err(e)
    }
    fn lire(k: &RegKey) -> String {
        k.get_raw_value("Path").ok().and_then(|v| String::from_reg_value(&v).ok()).unwrap_or_default()
    }
    fn ecrire(k: &RegKey, s: &str) -> Result<(), String> {
        let bytes: Vec<u8> = s.encode_utf16().chain(std::iter::once(0)).flat_map(|c| c.to_le_bytes()).collect();
        k.set_raw_value("Path", &RegValue { bytes, vtype: REG_EXPAND_SZ }).map_err(e)?;
        diffuser();
        Ok(())
    }
    /// Prévient les programmes ouverts que l'environnement a changé.
    fn diffuser() {
        use windows_sys::Win32::UI::WindowsAndMessaging::{SendMessageTimeoutW, HWND_BROADCAST, SMTO_ABORTIFHUNG, WM_SETTINGCHANGE};
        let s: Vec<u16> = "Environment\0".encode_utf16().collect();
        let mut res: usize = 0;
        unsafe {
            SendMessageTimeoutW(HWND_BROADCAST, WM_SETTINGCHANGE, 0, s.as_ptr() as isize, SMTO_ABORTIFHUNG, 3000, &mut res);
        }
    }
    pub fn ajouter(bin: &Path) -> Result<(), String> {
        let k = cle()?;
        let cur = lire(&k);
        let b = bin.display().to_string();
        if !cur.split(';').any(|p| p.trim_end_matches('\\').eq_ignore_ascii_case(b.trim_end_matches('\\'))) {
            let n = if cur.is_empty() { b } else { format!("{};{}", cur.trim_end_matches(';'), b) };
            ecrire(&k, &n)?;
        }
        Ok(())
    }
    pub fn retirer(bin: &Path) -> Result<bool, String> {
        let k = cle()?;
        let cur = lire(&k);
        let b = bin.display().to_string();
        let garde: Vec<&str> = cur.split(';').filter(|p| !p.trim_end_matches('\\').eq_ignore_ascii_case(b.trim_end_matches('\\'))).collect();
        if garde.len() == cur.split(';').count() {
            return Ok(false);
        }
        ecrire(&k, &garde.join(";"))?;
        Ok(true)
    }
}

#[cfg(windows)]
fn ajouter_path(d: &Path, log: &dyn Fn(String)) -> Result<(), String> {
    winpath::ajouter(&dossier_bin(d))?;
    log("PATH utilisateur mis à jour (rouvrez le terminal)".into());
    Ok(())
}

// ---------- installation / désinstallation ----------

fn installer(o: &Opts, rapport: &dyn Fn(f32, String)) -> Result<(), String> {
    let d = &o.dir;
    if d.exists() {
        let vide = fs::read_dir(d).map_err(e)?.next().is_none();
        if d.join(MARQUEUR).is_file() {
            fs::remove_dir_all(d).map_err(e)?;
        } else if !vide {
            return Err(format!(
                "{} existe déjà et n'a pas été créé par cet installateur. Choisissez un autre dossier.",
                d.display()
            ));
        }
    }
    fs::create_dir_all(d).map_err(e)?;
    rapport(0.02, "Préparation".into());

    let total = tar::Archive::new(GzDecoder::new(PAYLOAD))
        .entries()
        .map_err(e)?
        .count()
        .max(1);
    let mut fait = 0usize;
    let mut ar = tar::Archive::new(GzDecoder::new(PAYLOAD));
    ar.set_preserve_permissions(true);
    for entree in ar.entries().map_err(e)? {
        let mut en = entree.map_err(e)?;
        let p = en.path().map_err(e)?.into_owned();
        fait += 1;
        let saute = !o.tests && (p.starts_with("evana/.TEST") || p == Path::new("evana/lance_test.py"));
        if !saute {
            en.unpack_in(d).map_err(e)?;
        }
        if fait % 200 == 0 {
            rapport(0.02 + 0.8 * fait as f32 / total as f32, "Copie de Python et d'EVANA".into());
        }
    }
    rapport(0.85, "Python embarqué et EVANA copiés".into());

    fs::write(d.join(MARQUEUR), format!("version={}\nbuild={}\n", VERSION.trim(), build_id())).map_err(e)?;
    let bin = dossier_bin(d);
    fs::create_dir_all(&bin).map_err(e)?;
    let lanceur = bin.join(nom_lanceur());
    let script = if cfg!(windows) {
        "@echo off\r\n\"%~dp0..\\python\\python.exe\" \"%~dp0..\\evana\\EVANA\\main.py\" %*\r\n".to_string()
    } else {
        format!("#!/bin/sh\nexec \"{0}/python/bin/python3\" \"{0}/evana/EVANA/main.py\" \"$@\"\n", d.display())
    };
    fs::write(&lanceur, script).map_err(e)?;
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        fs::set_permissions(&lanceur, fs::Permissions::from_mode(0o755)).map_err(e)?;
    }
    rapport(0.92, format!("Commande créée : {}", lanceur.display()));

    if o.path {
        ajouter_path(d, &|m| rapport(0.96, m))?;
    }
    rapport(1.0, "Terminé".into());
    Ok(())
}

fn desinstaller(dir: &Path, log: &dyn Fn(String)) -> Result<(), String> {
    if dir.exists() {
        if !dir.join(MARQUEUR).is_file() {
            return Err(format!("{} n'a pas été créé par l'installateur : rien n'est supprimé.", dir.display()));
        }
        fs::remove_dir_all(dir).map_err(e)?;
        log(format!("Supprimé : {}", dir.display()));
    }
    retirer_path(dir, log)
}

#[cfg(windows)]
fn retirer_path(dir: &Path, log: &dyn Fn(String)) -> Result<(), String> {
    if winpath::retirer(&dossier_bin(dir))? {
        log("PATH utilisateur nettoyé".into());
    }
    Ok(())
}

#[cfg(unix)]
fn retirer_path(dir: &Path, log: &dyn Fn(String)) -> Result<(), String> {
    let l = dossier_bin(dir).join(nom_lanceur());
    if l.exists() {
        fs::remove_file(&l).map_err(e)?;
        log(format!("Supprimé : {}", l.display()));
    }
    for (f, _) in fichiers_shell() {
        if let Ok(t) = fs::read_to_string(&f) {
            if t.contains(DEBUT) {
                let reste = retirer_bloc(&t);
                if reste.trim().is_empty() {
                    fs::remove_file(&f).map_err(e)?;
                    log(format!("Supprimé (vide) : {}", f.display()));
                } else {
                    fs::write(&f, reste).map_err(e)?;
                    log(format!("PATH nettoyé : {}", f.display()));
                }
            }
        }
    }
    // dossiers devenus vides (ne supprime jamais un dossier non vide)
    for d in [dossier_bin(dir), home().join(".local/share"), home().join(".local"), home().join(".config/fish")] {
        if fs::remove_dir(&d).is_ok() {
            log(format!("Dossier vide supprimé : {}", d.display()));
        }
    }
    if let Some(parent) = dir.parent() {
        let _ = fs::remove_dir(parent);
    }
    Ok(())
}

// ---------- interface graphique ----------

enum Msg {
    Prog(f32, String),
    Fin(Result<(), String>),
}
enum Etape {
    Accueil,
    EnCours,
    Fini(Result<(), String>),
}

struct App {
    etape: Etape,
    dir: String,
    path: bool,
    tests: bool,
    desinst: bool,
    prog: f32,
    journal: Vec<String>,
    rx: Option<mpsc::Receiver<Msg>>,
    logo: egui::TextureHandle,
}

fn decoder_icone() -> (Vec<u8>, u32, u32) {
    let mut r = png::Decoder::new(ICONE).read_info().expect("png");
    let mut buf = vec![0; r.output_buffer_size()];
    let info = r.next_frame(&mut buf).expect("png");
    let (w, h) = (info.width, info.height);
    let rgba = match info.color_type {
        png::ColorType::Rgba => buf[..info.buffer_size()].to_vec(),
        png::ColorType::Rgb => buf[..info.buffer_size()]
            .chunks(3)
            .flat_map(|p| [p[0], p[1], p[2], 255])
            .collect(),
        _ => vec![0; (w * h * 4) as usize],
    };
    (rgba, w, h)
}

impl App {
    fn new(cc: &eframe::CreationContext<'_>) -> Self {
        let mut v = egui::Visuals::dark();
        v.panel_fill = NUIT;
        v.window_fill = NUIT;
        v.extreme_bg_color = MARINE;
        v.override_text_color = Some(ARGENT);
        v.selection.bg_fill = BLEU;
        v.widgets.inactive.bg_fill = MARINE;
        v.widgets.inactive.weak_bg_fill = MARINE;
        v.widgets.hovered.weak_bg_fill = Color32::from_rgb(0x12, 0x30, 0x66);
        cc.egui_ctx.set_visuals(v);
        let (rgba, w, h) = decoder_icone();
        let logo = cc.egui_ctx.load_texture(
            "logo",
            egui::ColorImage::from_rgba_unmultiplied([w as usize, h as usize], &rgba),
            Default::default(),
        );
        App {
            etape: Etape::Accueil,
            dir: dir_defaut().display().to_string(),
            path: true,
            tests: true,
            desinst: false,
            prog: 0.0,
            journal: vec![],
            rx: None,
            logo,
        }
    }

    fn lancer(&mut self, ctx: &egui::Context) {
        let o = Opts { dir: PathBuf::from(&self.dir), path: self.path, tests: self.tests };
        let (tx, rx) = mpsc::channel();
        let ctx = ctx.clone();
        thread::spawn(move || {
            let t2 = tx.clone();
            let c2 = ctx.clone();
            let r = installer(&o, &move |p, m| {
                let _ = t2.send(Msg::Prog(p, m));
                c2.request_repaint();
            });
            let _ = tx.send(Msg::Fin(r));
            ctx.request_repaint();
        });
        self.rx = Some(rx);
        self.prog = 0.0;
        self.desinst = false;
        self.journal.clear();
        self.etape = Etape::EnCours;
    }

    fn lancer_desinstall(&mut self, ctx: &egui::Context) {
        let dir = PathBuf::from(&self.dir);
        let (tx, rx) = mpsc::channel();
        let ctx = ctx.clone();
        thread::spawn(move || {
            let t2 = tx.clone();
            let r = desinstaller(&dir, &move |m| {
                let _ = t2.send(Msg::Prog(0.5, m));
            });
            let _ = tx.send(Msg::Fin(r));
            ctx.request_repaint();
        });
        self.rx = Some(rx);
        self.prog = 0.5;
        self.desinst = true;
        self.journal.clear();
        self.etape = Etape::EnCours;
    }
}

fn bouton_principal(ui: &mut egui::Ui, texte: &str) -> egui::Response {
    ui.add(
        egui::Button::new(RichText::new(texte).color(NUIT).strong().size(14.0))
            .fill(BLEU)
            .rounding(8.0)
            .min_size(egui::vec2(96.0, 30.0)),
    )
}

fn cadre_code() -> egui::Frame {
    egui::Frame::none().fill(Color32::from_rgb(0x05, 0x0B, 0x1F)).rounding(8.0).inner_margin(8.0)
}

impl eframe::App for App {
    fn update(&mut self, ctx: &egui::Context, _: &mut eframe::Frame) {
        if let Some(rx) = &self.rx {
            while let Ok(m) = rx.try_recv() {
                match m {
                    Msg::Prog(p, t) => {
                        self.prog = p;
                        if self.journal.last() != Some(&t) {
                            self.journal.push(t);
                        }
                    }
                    Msg::Fin(r) => self.etape = Etape::Fini(r),
                }
            }
        }
        let mut lancer = false;
        let mut quitter = false;
        let mut desinstaller_clic = false;
        let etat = etat_installation(Path::new(&self.dir));
        let deja = etat != Etat::Absent;

        // Boutons : barre fixe en bas, toujours visible.
        egui::TopBottomPanel::bottom("boutons")
            .frame(egui::Frame::none().fill(NUIT).inner_margin(egui::Margin { left: 16.0, right: 16.0, top: 6.0, bottom: 12.0 }))
            .show(ctx, |ui| {
                ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| match &self.etape {
                    Etape::Accueil => {
                        match &etat {
                            Etat::AJour(_) => {
                                ui.add_enabled(false, egui::Button::new("À jour ✔").rounding(8.0).min_size(egui::vec2(96.0, 30.0)));
                            }
                            Etat::Ancienne(_) => {
                                if bouton_principal(ui, "Mettre à jour").clicked() {
                                    lancer = true;
                                }
                            }
                            Etat::Absent => {
                                if bouton_principal(ui, "Installer").clicked() {
                                    lancer = true;
                                }
                            }
                        }
                        if ui.add(egui::Button::new("Quitter").rounding(8.0).min_size(egui::vec2(80.0, 30.0))).clicked() {
                            quitter = true;
                        }
                        if deja && ui.add(egui::Button::new("Désinstaller").rounding(8.0).min_size(egui::vec2(100.0, 30.0))).clicked() {
                            desinstaller_clic = true;
                        }
                    }
                    Etape::EnCours => {}
                    Etape::Fini(Ok(())) => {
                        if bouton_principal(ui, "Terminer").clicked() {
                            quitter = true;
                        }
                    }
                    Etape::Fini(Err(_)) => {
                        if bouton_principal(ui, "Fermer").clicked() {
                            quitter = true;
                        }
                    }
                });
            });

        egui::CentralPanel::default()
            .frame(egui::Frame::none().fill(NUIT).inner_margin(16.0))
            .show(ctx, |ui| match &self.etape {
                Etape::Accueil => {
                    ui.horizontal(|ui| {
                        ui.image((self.logo.id(), egui::vec2(48.0, 48.0)));
                        ui.label(RichText::new("Bienvenue dans EVANA").color(BLANC).size(20.0).strong());
                    });
                    ui.add_space(6.0);
                    ui.label("Pseudo-code algorithmique en français. Installation hors ligne, sans droits administrateur.");
                    ui.add_space(8.0);
                    ui.label(RichText::new("Dossier d'installation").size(11.0));
                    ui.add(egui::TextEdit::singleline(&mut self.dir).font(egui::TextStyle::Monospace).desired_width(f32::INFINITY));
                    ui.add_space(6.0);
                    ui.checkbox(&mut self.path, "Ajouter « evana » au PATH");
                    ui.checkbox(&mut self.tests, "Inclure les exercices et les tests");
                    ui.add_space(4.0);
                    match &etat {
                        Etat::AJour(v) => { ui.label(RichText::new(format!("EVANA {v} est déjà installé : c'est la dernière version.")).color(BLEU)); }
                        Etat::Ancienne(v) => { ui.label(RichText::new(format!("EVANA {v} est installé. Version proposée : {}.", VERSION.trim())).color(BLEU)); }
                        Etat::Absent => {}
                    }
                }
                Etape::EnCours => {
                    ui.label(RichText::new(if self.desinst { "Désinstallation…" } else { "Installation en cours…" }).color(BLANC).size(20.0).strong());
                    ui.add_space(8.0);
                    ui.add(egui::ProgressBar::new(self.prog).fill(BLEU).show_percentage().rounding(6.0));
                    ui.add_space(8.0);
                    cadre_code().show(ui, |ui| {
                        ui.set_min_size(egui::vec2(ui.available_width(), 80.0));
                        for l in self.journal.iter().rev().take(5).rev() {
                            ui.horizontal(|ui| {
                                ui.label(RichText::new("ok").monospace().color(BLEU));
                                ui.label(RichText::new(l).monospace().size(11.0));
                            });
                        }
                    });
                    ctx.request_repaint_after(Duration::from_millis(100));
                }
                Etape::Fini(Ok(())) => {
                    if self.desinst {
                        ui.label(RichText::new("✔  EVANA est désinstallé").color(BLANC).size(20.0).strong());
                        ui.add_space(8.0);
                        ui.label("Le dossier, la commande et le PATH ont été nettoyés.");
                        return;
                    }
                    ui.label(RichText::new("✔  EVANA est installé").color(BLANC).size(20.0).strong());
                    ui.add_space(8.0);
                    ui.label("Ouvrez un nouveau terminal, puis :");
                    ui.add_space(4.0);
                    cadre_code().show(ui, |ui| {
                        ui.set_width(ui.available_width());
                        ui.label(RichText::new("$ evana helloWorld.algo").monospace().color(BLANC));
                    });
                    ui.add_space(4.0);
                    ui.label("Vérification : evana test");
                }
                Etape::Fini(Err(m)) => {
                    ui.label(RichText::new("L'installation a échoué").color(BLANC).size(20.0).strong());
                    ui.add_space(8.0);
                    ui.label(m.as_str());
                }
            });
        if lancer {
            self.lancer(ctx);
        }
        if desinstaller_clic {
            self.lancer_desinstall(ctx);
        }
        if quitter {
            ctx.send_viewport_cmd(egui::ViewportCommand::Close);
        }
    }
}

fn lancer_gui() -> Result<(), String> {
    #[cfg(windows)]
    unsafe {
        windows_sys::Win32::System::Console::FreeConsole();
    }
    let (rgba, w, h) = decoder_icone();
    let taille = [440.0, 300.0];
    let opts = eframe::NativeOptions {
        viewport: egui::ViewportBuilder::default()
            .with_inner_size(taille)
            .with_min_inner_size(taille)
            .with_max_inner_size(taille)
            .with_resizable(false)
            .with_maximize_button(false)
            .with_title("Installateur EVANA")
            .with_icon(egui::IconData { rgba, width: w, height: h }),
        ..Default::default()
    };
    eframe::run_native("Installateur EVANA", opts, Box::new(|cc| Ok(Box::new(App::new(cc))))).map_err(e)
}

// ---------- ligne de commande ----------

fn aide() {
    println!("Installateur EVANA\n\nOptions :\n  --cli          pas d'interface graphique\n  --yes          ne rien demander\n  --dir DOSSIER  dossier d'installation\n  --no-path      ne pas modifier le PATH\n  --no-tests     ne pas installer exercices et tests\n  --force        réinstaller même si déjà à jour\n  --uninstall    désinstaller\n  --help         cette aide");
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.iter().any(|a| a == "--help" || a == "-h") {
        return aide();
    }
    let mut o = Opts { dir: dir_defaut(), path: true, tests: true };
    let (mut cli, mut oui, mut desinst, mut force) = (false, false, false, false);
    let mut i = 0;
    while i < args.len() {
        match args[i].as_str() {
            "--cli" => cli = true,
            "--yes" | "-y" => oui = true,
            "--uninstall" => desinst = true,
            "--force" => force = true,
            "--no-path" => o.path = false,
            "--no-tests" => o.tests = false,
            "--dir" => {
                i += 1;
                match args.get(i) {
                    Some(d) => o.dir = PathBuf::from(d),
                    None => {
                        eprintln!("--dir attend un dossier");
                        std::process::exit(2);
                    }
                }
            }
            a => {
                eprintln!("Option inconnue : {a}");
                std::process::exit(2);
            }
        }
        i += 1;
    }

    if desinst {
        match desinstaller(&o.dir, &|m| println!("{m}")) {
            Ok(()) => println!("EVANA est désinstallé."),
            Err(m) => {
                eprintln!("Erreur : {m}");
                std::process::exit(1);
            }
        }
        return;
    }

    if !force && (cli || oui) {
        match etat_installation(&o.dir) {
            Etat::AJour(v) => {
                println!("EVANA {v} est déjà installé dans {} : c'est la dernière version. Rien à faire (--force pour réinstaller).", o.dir.display());
                return;
            }
            Etat::Ancienne(v) => println!("Mise à jour d'EVANA {v} vers {}.", VERSION.trim()),
            Etat::Absent => {}
        }
    }
    let sans_ecran = cfg!(target_os = "linux")
        && std::env::var_os("DISPLAY").is_none()
        && std::env::var_os("WAYLAND_DISPLAY").is_none();
    if !cli && !oui && !sans_ecran && lancer_gui().is_ok() {
        return;
    }

    println!("Installation d'EVANA dans {}", o.dir.display());
    if !oui {
        println!("Continuer ? [O/n] ");
        let mut r = String::new();
        let _ = std::io::stdin().read_line(&mut r);
        if r.trim().to_lowercase().starts_with('n') {
            println!("Annulé.");
            return;
        }
    }
    match installer(&o, &|p, m| println!("[{:>3}%] {m}", (p * 100.0) as u32)) {
        Ok(()) => println!("\nEVANA est installé. Ouvrez un nouveau terminal puis : evana helloWorld.algo"),
        Err(m) => {
            eprintln!("Erreur : {m}");
            std::process::exit(1);
        }
    }
}
