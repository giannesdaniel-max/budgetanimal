# Create a Start Menu shortcut so Budget Animal can be launched and pinned
# like a native Windows application. Run from the budget-animal folder:
#   powershell -ExecutionPolicy Bypass -File .\scripts\install_shortcut.ps1
# Optional:
#   powershell -ExecutionPolicy Bypass -File .\scripts\install_shortcut.ps1 -Desktop
#
# ASCII-only so Windows PowerShell 5.1 can parse this file.

param(
    [switch]$Desktop
)

$ErrorActionPreference = "Stop"
$AppRoot = Split-Path -Parent $PSScriptRoot
$VenvPythonw = Join-Path $AppRoot ".venv\Scripts\pythonw.exe"
$MainPy = Join-Path $AppRoot "main.py"
$IconPath = Join-Path $AppRoot "assets\budget_animal.ico"
$StartMenuDir = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs"
$ShortcutName = "Budget Animal.lnk"
$StartMenuShortcut = Join-Path $StartMenuDir $ShortcutName
$AppUserModelId = "BudgetAnimal.SpendingLog"
$Description = "Budget Animal"

if (-not (Test-Path $MainPy)) {
    throw "Budget Animal entry point not found at $MainPy. Run this script from the budget-animal folder."
}

if (-not (Test-Path $IconPath)) {
    throw "Budget Animal icon not found at $IconPath. Restore assets\budget_animal.ico and try again."
}

if (-not (Test-Path $VenvPythonw)) {
    Write-Host "The project virtual environment was not found at:"
    Write-Host "  $AppRoot\.venv"
    Write-Host "Create it first, then re-run this installer:"
    Write-Host "  py -3.12 -m venv .venv"
    Write-Host "  .\.venv\Scripts\Activate.ps1"
    Write-Host "  pip install -r requirements.txt"
    throw "pythonw.exe is not available at $VenvPythonw. Create .venv first so the shortcut can launch Budget Animal without a console window."
}

$TargetPath = $VenvPythonw
$Arguments = '"' + $MainPy + '"'

# WScript.Shell cannot set System.AppUserModel.ID. Build the .lnk through
# IShellLink + IPropertyStore so the taskbar can treat Budget Animal as its
# own app. C# 5 syntax keeps this compiling under Windows PowerShell 5.1.
$ShortcutType = "BudgetAnimalShortcut.Lnk"
if (-not ($ShortcutType -as [type])) {
    Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;

namespace BudgetAnimalShortcut {
    [ComImport, Guid("00021401-0000-0000-C000-000000000046")]
    public class CShellLink {}

    [ComImport, InterfaceType(ComInterfaceType.InterfaceIsIUnknown),
     Guid("000214F9-0000-0000-C000-000000000046")]
    public interface IShellLinkW {
        void GetPath([Out, MarshalAs(UnmanagedType.LPWStr)] System.Text.StringBuilder pszFile, int cch, IntPtr pfd, int fFlags);
        void GetIDList(out IntPtr ppidl);
        void SetIDList(IntPtr pidl);
        void GetDescription([Out, MarshalAs(UnmanagedType.LPWStr)] System.Text.StringBuilder pszName, int cch);
        void SetDescription([MarshalAs(UnmanagedType.LPWStr)] string pszName);
        void GetWorkingDirectory([Out, MarshalAs(UnmanagedType.LPWStr)] System.Text.StringBuilder pszDir, int cch);
        void SetWorkingDirectory([MarshalAs(UnmanagedType.LPWStr)] string pszDir);
        void GetArguments([Out, MarshalAs(UnmanagedType.LPWStr)] System.Text.StringBuilder pszArgs, int cch);
        void SetArguments([MarshalAs(UnmanagedType.LPWStr)] string pszArgs);
        void GetHotkey(out short pwHotkey);
        void SetHotkey(short wHotkey);
        void GetShowCmd(out int piShowCmd);
        void SetShowCmd(int iShowCmd);
        void GetIconLocation([Out, MarshalAs(UnmanagedType.LPWStr)] System.Text.StringBuilder pszIconPath, int cch, out int piIcon);
        void SetIconLocation([MarshalAs(UnmanagedType.LPWStr)] string pszIconPath, int iIcon);
        void SetRelativePath([MarshalAs(UnmanagedType.LPWStr)] string pszPathRel, int dwReserved);
        void Resolve(IntPtr hwnd, int fFlags);
        void SetPath([MarshalAs(UnmanagedType.LPWStr)] string pszFile);
    }

    [ComImport, InterfaceType(ComInterfaceType.InterfaceIsIUnknown),
     Guid("0000010b-0000-0000-C000-000000000046")]
    public interface IPersistFile {
        void GetClassID(out Guid pClassID);
        [PreserveSig] int IsDirty();
        void Load([MarshalAs(UnmanagedType.LPWStr)] string pszFileName, uint dwMode);
        void Save([MarshalAs(UnmanagedType.LPWStr)] string pszFileName, [MarshalAs(UnmanagedType.Bool)] bool fRemember);
        void SaveCompleted([MarshalAs(UnmanagedType.LPWStr)] string pszFileName);
        void GetCurFile([MarshalAs(UnmanagedType.LPWStr)] out string ppszFileName);
    }

    [StructLayout(LayoutKind.Sequential, Pack = 4)]
    public struct PROPERTYKEY {
        public Guid fmtid;
        public uint pid;
    }

    [StructLayout(LayoutKind.Explicit)]
    public struct PROPVARIANT {
        [FieldOffset(0)] public ushort vt;
        [FieldOffset(8)] public IntPtr p;
    }

    [ComImport, InterfaceType(ComInterfaceType.InterfaceIsIUnknown),
     Guid("886d8eeb-8cf2-4446-8d02-cdba1dbdcf99")]
    public interface IPropertyStore {
        void GetCount(out uint n);
        void GetAt(uint i, out PROPERTYKEY key);
        void GetValue(ref PROPERTYKEY key, out PROPVARIANT pv);
        void SetValue(ref PROPERTYKEY key, ref PROPVARIANT pv);
        void Commit();
    }

    public static class Lnk {
        [DllImport("ole32.dll")]
        static extern int PropVariantClear(ref PROPVARIANT pv);

        const ushort VT_LPWSTR = 31;

        static PROPERTYKEY AppUserModelIdKey() {
            PROPERTYKEY key = new PROPERTYKEY();
            key.fmtid = new Guid("9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3");
            key.pid = 5;
            return key;
        }

        public static void Create(
            string lnk,
            string target,
            string args,
            string workdir,
            string icon,
            int iconIndex,
            string desc,
            string appId,
            int showCmd
        ) {
            IShellLinkW link = (IShellLinkW)new CShellLink();
            link.SetPath(target);
            if (!string.IsNullOrEmpty(args)) {
                link.SetArguments(args);
            }
            if (!string.IsNullOrEmpty(workdir)) {
                link.SetWorkingDirectory(workdir);
            }
            if (!string.IsNullOrEmpty(icon)) {
                link.SetIconLocation(icon, iconIndex);
            }
            if (!string.IsNullOrEmpty(desc)) {
                link.SetDescription(desc);
            }
            link.SetShowCmd(showCmd);
            if (!string.IsNullOrEmpty(appId)) {
                IPropertyStore store = (IPropertyStore)link;
                PROPERTYKEY key = AppUserModelIdKey();
                PROPVARIANT pv = new PROPVARIANT();
                pv.vt = VT_LPWSTR;
                pv.p = Marshal.StringToCoTaskMemUni(appId);
                try {
                    store.SetValue(ref key, ref pv);
                    store.Commit();
                } finally {
                    PropVariantClear(ref pv);
                }
            }
            ((IPersistFile)link).Save(lnk, true);
        }
    }
}
'@
}

function New-BudgetAnimalShortcut {
    param(
        [Parameter(Mandatory = $true)]
        [string]$ShortcutPath
    )

    [BudgetAnimalShortcut.Lnk]::Create(
        $ShortcutPath,
        $TargetPath,
        $Arguments,
        $AppRoot,
        $IconPath,
        0,
        $Description,
        $AppUserModelId,
        1
    )
}

function Assert-ShortcutAppId {
    param(
        [Parameter(Mandatory = $true)]
        [string]$ShortcutPath
    )

    $Shell = New-Object -ComObject Shell.Application
    $Folder = $Shell.Namespace((Split-Path -Parent $ShortcutPath))
    $Item = $Folder.ParseName((Split-Path -Leaf $ShortcutPath))
    $StoredId = $Item.ExtendedProperty("System.AppUserModel.ID")
    if ($StoredId -ne $AppUserModelId) {
        throw "Shortcut AppUserModelID was '$StoredId', expected '$AppUserModelId'."
    }
}

if (-not (Test-Path $StartMenuDir)) {
    New-Item -ItemType Directory -Path $StartMenuDir | Out-Null
}

New-BudgetAnimalShortcut -ShortcutPath $StartMenuShortcut
Assert-ShortcutAppId -ShortcutPath $StartMenuShortcut
Write-Host "Created Start Menu shortcut:"
Write-Host "  $StartMenuShortcut"

if ($Desktop) {
    $DesktopDir = [Environment]::GetFolderPath("Desktop")
    $DesktopShortcut = Join-Path $DesktopDir $ShortcutName
    New-BudgetAnimalShortcut -ShortcutPath $DesktopShortcut
    Assert-ShortcutAppId -ShortcutPath $DesktopShortcut
    Write-Host "Created Desktop shortcut:"
    Write-Host "  $DesktopShortcut"
}

Write-Host ""
# Refresh the Windows icon cache so a replaced budget_animal.ico shows up
# on the shortcut, Start Menu, and pinned Taskbar button.
$Ie4u = Join-Path $env:SystemRoot "System32\ie4uinit.exe"
if (Test-Path $Ie4u) {
    & $Ie4u -show
}

Write-Host "Budget Animal will start with pythonw.exe, so no console window appears."
Write-Host "Next: Open Start, search Budget Animal, right-click -> Pin to taskbar"
