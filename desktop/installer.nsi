Unicode true
!include "MUI2.nsh"
!include "LogicLib.nsh"
!include "FileFunc.nsh"
!include "x64.nsh"
!include "WinVer.nsh"
!include "nsDialogs.nsh"
Name "MBANI Academy"
OutFile "${OUTPUT}"
InstallDir "$LOCALAPPDATA\Programs\MBANI Academy"
InstallDirRegKey HKCU "Software\MBANI\Academy" "InstallDir"
RequestExecutionLevel user
SetCompressor lzma
SetFont "Segoe UI" 10
ShowInstDetails show
ShowUninstDetails show
VIProductVersion "${VERSION}.0"
VIAddVersionKey "ProductName" "MBANI Academy"
VIAddVersionKey "FileDescription" "MBANI Academy offline Windows setup"
VIAddVersionKey "FileVersion" "${VERSION}"
VIAddVersionKey "LegalCopyright" "MBANI"
Var TestMode
Var DependencyReport
Var DependencySummary
Var FrameworkRelease
Var DependencyDialog
Var DependencyButton
Var CoreOnly
Var DownloadTools
Var BootstrapProblem

!define MUI_ICON "${APP_ICON}"
!define MUI_UNICON "${APP_ICON}"
!define MUI_WELCOMEFINISHPAGE_BITMAP "${BRAND_ASSETS}\setup-sidebar.bmp"
!define MUI_UNWELCOMEFINISHPAGE_BITMAP "${BRAND_ASSETS}\setup-sidebar.bmp"
!define MUI_WELCOMEFINISHPAGE_BITMAP_STRETCH AspectFitHeight
!define MUI_UNWELCOMEFINISHPAGE_BITMAP_STRETCH AspectFitHeight
!define MUI_HEADERIMAGE
!define MUI_HEADERIMAGE_RIGHT
!define MUI_HEADERIMAGE_BITMAP "${BRAND_ASSETS}\setup-header.bmp"
!define MUI_HEADERIMAGE_UNBITMAP "${BRAND_ASSETS}\setup-header.bmp"
!define MUI_HEADERIMAGE_BITMAP_STRETCH AspectFitHeight
!define MUI_HEADERIMAGE_UNBITMAP_STRETCH AspectFitHeight
!define MUI_BGCOLOR "101215"
!define MUI_TEXTCOLOR "F3F4F6"
!define MUI_HEADER_TRANSPARENT_TEXT
!define MUI_WELCOMEPAGE_TITLE "Install MBANI Academy"
!define MUI_WELCOMEPAGE_TEXT "Learn on your Windows PC, including offline.$\r$\n$\r$\nThe Academy runtime is included. You do not need to install Python.$\r$\n$\r$\nYour learning progress is kept separately from the app. Updates and uninstalling retain that progress."
Page custom BootstrapPrerequisitePage BootstrapPrerequisiteLeave
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
Page custom DependencyPage DependencyLeave
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_TITLE "MBANI Academy is installed"
!define MUI_FINISHPAGE_TEXT "$DependencySummary$\r$\n$\r$\nOpen MBANI Academy from your desktop or Start menu. Reopen Learning tools to review official links and recheck installations."
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

!macro CheckClosed
  System::Call 'kernel32::OpenMutexW(i 0x100000, i 0, w "Local\MBANI.Academy.SetupGuard") p .r0'
  ${If} $0 != 0
    System::Call 'kernel32::CloseHandle(p r0)'
    IfSilent +2
      MessageBox MB_OK|MB_ICONINFORMATION "Close the MBANI Academy launcher before installing or uninstalling. Your progress will be retained."
    SetErrorLevel 2
    Abort
  ${EndIf}
!macroend

Function .onInit
  SetShellVarContext current
  StrCpy $TestMode "0"
  StrCpy $CoreOnly "0"
  StrCpy $DownloadTools "0"
  StrCpy $DependencyReport ""
  ${GetParameters} $R0
  ClearErrors
  ${GetOptions} $R0 "/TESTMODE" $R1
  ${IfNot} ${Errors}
    StrCpy $TestMode "1"
  ${EndIf}
  ClearErrors
  ${GetOptions} $R0 "/COREONLY" $R1
  ${IfNot} ${Errors}
    StrCpy $CoreOnly "1"
  ${EndIf}
  ClearErrors
  ${GetOptions} $R0 "/DOWNLOADTOOLS" $R1
  ${IfNot} ${Errors}
    StrCpy $DownloadTools "1"
  ${EndIf}
  Call ReadFramework
  IfSilent engine_only
  ${IfNot} ${RunningX64}
    StrCpy $BootstrapProblem "MBANI Academy needs 64-bit Windows 10 or newer."
    Return
  ${EndIf}
  ${IfNot} ${AtLeastWin10}
    StrCpy $BootstrapProblem "MBANI Academy needs Windows 10 or newer."
    Return
  ${EndIf}
  ${If} $FrameworkRelease < 528040
    StrCpy $BootstrapProblem "Install .NET Framework 4.8 or newer from Microsoft, then choose Check again. Your existing apps and saved progress will be retained."
    Return
  ${EndIf}
  Call RunDarkBootstrap
  Quit
  engine_only:
  ${IfNot} ${RunningX64}
    SetErrorLevel 5
    Abort
  ${EndIf}
  ${IfNot} ${AtLeastWin10}
    SetErrorLevel 5
    Abort
  ${EndIf}
  !insertmacro CheckClosed
  ReadEnvStr $DependencyReport "ACADEMY_SETUP_REPORT"
  ${If} $DependencyReport != ""
    IfFileExists "$DependencyReport" +2
      StrCpy $DependencyReport ""
  ${EndIf}
FunctionEnd

Function RunDarkBootstrap
  Call PrepareDependencyCheck
  File "/oname=MBANI Setup Host.exe" "${BOOTSTRAP}"
  File "/oname=MBANI Setup Host.exe.config" "${BOOTSTRAP}.config"
  StrCpy $R2 ""
  ${If} $TestMode == "1"
    StrCpy $R2 " --test-mode"
  ${EndIf}
  ExecWait '$\"$PLUGINSDIR\MBANI Setup Host.exe$\" --engine $\"$EXEPATH$\" --default-dir $\"$INSTDIR$\" --file-count ${PAYLOAD_COUNT} --report $\"$DependencyReport$\"$R2' $0
  SetErrorLevel $0
FunctionEnd

Function BootstrapPrerequisitePage
  SetCtlColors $HWNDPARENT "F3F4F6" "101215"
  System::Call 'dwmapi::DwmSetWindowAttribute(p $HWNDPARENT, i 20, *i 1, i 4)'
  nsDialogs::Create 1018
  Pop $DependencyDialog
  SetCtlColors $DependencyDialog "F3F4F6" "101215"
  ${NSD_CreateLabel} 0 0 100% 80u "$BootstrapProblem"
  Pop $0
  SetCtlColors $0 "F3F4F6" "101215"
  ${NSD_CreateButton} 0 100u 100% 25u "Open Microsoft .NET Framework download"
  Pop $DependencyButton
  SetCtlColors $DependencyButton "101215" "D8DADD"
  ${NSD_OnClick} $DependencyButton OpenFrameworkDownload
  GetDlgItem $0 $HWNDPARENT 1
  SendMessage $0 ${WM_SETTEXT} 0 "STR:Check again"
  nsDialogs::Show
FunctionEnd

Function BootstrapPrerequisiteLeave
  ${IfNot} ${RunningX64}
    Abort
  ${EndIf}
  ${IfNot} ${AtLeastWin10}
    Abort
  ${EndIf}
  Call ReadFramework
  ${If} $FrameworkRelease < 528040
    Abort
  ${EndIf}
  Call RunDarkBootstrap
  Quit
FunctionEnd

Function ReadFramework
  SetRegView 64
  ClearErrors
  ReadRegDWORD $FrameworkRelease HKLM "SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full" "Release"
  ${If} ${Errors}
    StrCpy $FrameworkRelease 0
  ${EndIf}
  SetRegView 32
FunctionEnd

Function PrepareDependencyCheck
  InitPluginsDir
  SetOutPath "$PLUGINSDIR"
  File "/oname=MBANI Setup Check.exe" "${PAYLOAD}\MBANI Setup Check.exe"
  File "/oname=MBANI Setup Check.exe.config" "${PAYLOAD}\MBANI Setup Check.exe.config"
  File "/oname=dependencies.json" "${PAYLOAD}\dependencies.json"
  File "/oname=probe_environment.py" "${PAYLOAD}\probe_environment.py"
  File "/oname=private-tools.json" "${PAYLOAD}\private-tools.json"
  File "/oname=requirements-science.lock" "${PAYLOAD}\requirements-science.lock"
  File "/oname=setup-wordmark.png" "${PAYLOAD}\setup-wordmark.png"
  StrCpy $DependencyReport "$PLUGINSDIR\dependency-report.json"
FunctionEnd

Function OpenFrameworkDownload
  ExecShell "open" "https://dotnet.microsoft.com/en-us/download/dotnet-framework"
FunctionEnd

Function RunInteractiveDependencyCheck
  Call PrepareDependencyCheck
  ExecWait '$\"$PLUGINSDIR\MBANI Setup Check.exe$\" --setup --owner $HWNDPARENT --tools-root $\"$INSTDIR\Tools$\" --report $\"$DependencyReport$\"' $0
  ${If} $0 != 0
    ${If} $0 != 2
      MessageBox MB_OK|MB_ICONSTOP "The learning-tools check could not finish. Setup has not installed the Academy. Run setup again after checking its prerequisites."
    ${EndIf}
    SetErrorLevel $0
    Quit
  ${EndIf}
FunctionEnd

Function DependencyPage
  Call ReadFramework
  ${If} $FrameworkRelease >= 528040
    Call RunInteractiveDependencyCheck
    Abort
  ${EndIf}
  !insertmacro MUI_HEADER_TEXT "Prepare learning tools" "A Windows prerequisite is missing."
  nsDialogs::Create 1018
  Pop $DependencyDialog
  ${NSD_CreateLabel} 0 0 100% 45u ".NET Framework 4.8 or newer is required for the Windows launcher and dependency checker. Install it from Microsoft's official website, then return here and click Next to recheck."
  Pop $0
  ${NSD_CreateText} 0 55u 100% 30u "https://dotnet.microsoft.com/en-us/download/dotnet-framework"
  Pop $0
  SendMessage $0 ${EM_SETREADONLY} 1 0
  ${NSD_CreateButton} 0 95u 85% 22u "Open official Microsoft download"
  Pop $DependencyButton
  ${NSD_OnClick} $DependencyButton OpenFrameworkDownload
  nsDialogs::Show
FunctionEnd

Function DependencyLeave
  Call ReadFramework
  ${If} $FrameworkRelease < 528040
    MessageBox MB_OK|MB_ICONINFORMATION "The required .NET Framework is still missing. Install it from Microsoft, then recheck."
    Abort
  ${EndIf}
  ${If} $DependencyReport == ""
    Call RunInteractiveDependencyCheck
  ${EndIf}
FunctionEnd

Section "MBANI Academy" Main
  ; Silent installs still perform a real read-only check and retain pending
  ; external tools; they must never imply full advanced readiness.
  ${If} $DependencyReport == ""
    Call ReadFramework
    ${If} $FrameworkRelease < 528040
      SetErrorLevel 5
      Abort
    ${EndIf}
    Call PrepareDependencyCheck
    ExecWait '$\"$PLUGINSDIR\MBANI Setup Check.exe$\" --check-location $\"$INSTDIR$\" --report $\"$PLUGINSDIR\location.ini$\"' $0
    ${If} $0 != 0
      SetErrorLevel $0
      Abort
    ${EndIf}
    ReadINIStr $INSTDIR "$PLUGINSDIR\location.ini" "Install" "path"
    ${If} $DownloadTools == "1"
      ExecWait '$\"$PLUGINSDIR\MBANI Setup Check.exe$\" --install-private --tools-root $\"$INSTDIR\Tools$\" --report $\"$DependencyReport$\"' $0
    ${Else}
      ExecWait '$\"$PLUGINSDIR\MBANI Setup Check.exe$\" --configure --tools-root $\"$INSTDIR\Tools$\" --report $\"$DependencyReport$\"' $0
    ${EndIf}
    ${If} $0 != 0
      SetErrorLevel $0
      Abort
    ${EndIf}
    ReadINIStr $0 "$DependencyReport.ini" "Readiness" "advanced_ready"
    ${If} $0 != "1"
    ${AndIf} $CoreOnly != "1"
      ; Silent callers must explicitly choose /COREONLY if external tools
      ; are still missing. A generic /S must not imply complete readiness.
      SetErrorLevel 6
      Abort
    ${EndIf}
  ${EndIf}
  ClearErrors
  SetOutPath "$INSTDIR"
  IfErrors academy_install_failed
  SetOverwrite on
  !include "${INSTALL_LIST}"
  ClearErrors
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  IfErrors academy_install_failed
  WriteINIStr "$INSTDIR\install-state.ini" "Install" "TestMode" "$TestMode"
  IfErrors academy_install_failed
  CopyFiles /SILENT "$DependencyReport" "$INSTDIR\dependency-report.json"
  IfErrors academy_install_failed
  CopyFiles /SILENT "$DependencyReport.ini" "$INSTDIR\dependency-report.json.ini"
  ReadINIStr $0 "$DependencyReport.ini" "Readiness" "advanced_ready"
  ${If} $0 == "1"
    StrCpy $DependencySummary "Academy installed. All listed learning tools were detected. Detected tools have been connected; Academy configuration is kept separately."
  ${Else}
    ReadINIStr $1 "$DependencyReport.ini" "Readiness" "pending"
    StrCpy $DependencySummary "Academy installed. Advanced learning tools are still pending: $1. Open Learning tools and choose Prepare missing tools to prepare them."
  ${EndIf}
  ${If} $TestMode != "1"
    CreateDirectory "$LOCALAPPDATA\MBANI Academy\Learner"
    CopyFiles /SILENT "$DependencyReport" "$LOCALAPPDATA\MBANI Academy\Learner\dependencies.json"
    CreateDirectory "$SMPROGRAMS\MBANI Academy"
    CreateShortcut "$SMPROGRAMS\MBANI Academy\MBANI Academy.lnk" "$INSTDIR\MBANI Academy.exe"
    CreateShortcut "$SMPROGRAMS\MBANI Academy\Uninstall.lnk" "$INSTDIR\Uninstall.exe"
    CreateShortcut "$SMPROGRAMS\MBANI Academy\Learning tools.lnk" "$INSTDIR\MBANI Setup Check.exe" '--setup --tools-root $\"$INSTDIR\Tools$\" --report $\"$LOCALAPPDATA\MBANI Academy\Learner\dependencies.json$\"'
    CreateShortcut "$DESKTOP\MBANI Academy.lnk" "$INSTDIR\MBANI Academy.exe"
    WriteRegStr HKCU "Software\MBANI\Academy" "InstallDir" "$INSTDIR"
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\MBANI Academy" "DisplayName" "MBANI Academy"
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\MBANI Academy" "DisplayVersion" "${VERSION}"
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\MBANI Academy" "Publisher" "MBANI"
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\MBANI Academy" "InstallLocation" "$INSTDIR"
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\MBANI Academy" "DisplayIcon" "$INSTDIR\MBANI Academy.exe"
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\MBANI Academy" "UninstallString" '$\"$INSTDIR\Uninstall.exe$\"'
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\MBANI Academy" "QuietUninstallString" '$\"$INSTDIR\Uninstall.exe$\" /S'
    WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\MBANI Academy" "NoModify" 1
    WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\MBANI Academy" "NoRepair" 1
  ${EndIf}
  Goto academy_install_finished
  academy_install_failed:
    IfSilent +2
      MessageBox MB_OK|MB_ICONSTOP "Installation could not finish in the selected folder. Your saved progress is unchanged. Choose a writable folder for this Windows user and retry."
    SetErrorLevel 3
    Abort
  academy_install_finished:
SectionEnd

Function un.onInit
  !insertmacro CheckClosed
  SetShellVarContext current
  ReadINIStr $TestMode "$INSTDIR\install-state.ini" "Install" "TestMode"
FunctionEnd

Function .onInstFailed
  SetErrorLevel 3
FunctionEnd

Section "Uninstall"
  ; The generated list deletes only installed files, never a recursive directory.
  ; Learner data lives outside INSTDIR and is intentionally never referenced here.
  !include "${DELETE_LIST}"
  Delete "$INSTDIR\install-state.ini"
  Delete "$INSTDIR\dependency-report.json"
  Delete "$INSTDIR\dependency-report.json.ini"
  ${If} $TestMode != "1"
    Delete "$DESKTOP\MBANI Academy.lnk"
    Delete "$SMPROGRAMS\MBANI Academy\MBANI Academy.lnk"
    Delete "$SMPROGRAMS\MBANI Academy\Uninstall.lnk"
    Delete "$SMPROGRAMS\MBANI Academy\Learning tools.lnk"
    RMDir "$SMPROGRAMS\MBANI Academy"
    DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\MBANI Academy"
    DeleteRegKey HKCU "Software\MBANI\Academy"
  ${EndIf}
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
SectionEnd
