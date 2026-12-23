; ============================================================
;  ThermoRTC - Script d'installation (Inno Setup)
;  Cree un installateur classique : raccourci Bureau, raccourci
;  Menu Demarrer, entree dans "Applications et fonctionnalites"
;  avec desinstallation propre.
; ============================================================

#define MyAppName "ThermoRTC"
#define MyAppVersion "3.0"
#define MyAppPublisher "ThermoRTC"
#define MyAppExeName "ThermoRTC.exe"

[Setup]
AppId={{A9F2E6B2-6C6E-4C7A-9C7E-THERMORTC001}}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
; Icone affichee dans l'installateur et dans "Applications et fonctionnalites"
SetupIconFile=assets\icon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
; Cree le dossier de sortie "installateur"
OutputDir=installateur
OutputBaseFilename=ThermoRTC
Compression=lzma
SolidCompression=yes
WizardStyle=modern
; Permet de choisir Programmes ou Bureau (utilisateur standard, sans droits admin)
PrivilegesRequired=lowest
; Affiche la politique de confidentialite dans une page de l'assistant
; d'installation (avant le choix du dossier de destination), avec un
; simple bouton "Suivant" - pas de case a cocher a accepter, car ce
; n'est pas un contrat de licence mais une information transparente
; sur l'absence de collecte de donnees.
InfoBeforeFile=assets\POLITIQUE_CONFIDENTIALITE.txt

[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

[Tasks]
Name: "desktopicon"; Description: "Créer une icône sur le Bureau"; GroupDescription: "Raccourcis :"; Flags: checkedonce

[Files]
; Le fichier .exe genere par PyInstaller (etape precedente : build_exe.bat)
Source: "dist\ThermoRTC.exe"; DestDir: "{app}"; Flags: ignoreversion
; Politique de confidentialite : copiee dans le dossier d'installation pour
; rester consultable a tout moment apres l'installation (menu Demarrer)
Source: "assets\POLITIQUE_CONFIDENTIALITE.txt"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
; Raccourci dans le Menu Demarrer
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"
; Raccourci sur le Bureau (si la case est cochee pendant l'installation)
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"; Tasks: desktopicon
; Raccourci Menu Demarrer vers la politique de confidentialite
Name: "{group}\Politique de confidentialité"; Filename: "{app}\POLITIQUE_CONFIDENTIALITE.txt"
; Entree de desinstallation dans le Menu Demarrer
Name: "{group}\Désinstaller {#MyAppName}"; Filename: "{uninstallexe}"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Lancer {#MyAppName}"; Flags: nowait postinstall skipifsilent
