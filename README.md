# Meridia Port

## ⬇ [DOWNLOAD THE APP (Windows, 387 MB)](https://github.com/sunilkv009-coder/meridia-port/archive/refs/heads/windows-app.zip)

The same link as text:

```
https://github.com/sunilkv009-coder/meridia-port/archive/refs/heads/windows-app.zip
```

Extract the zip, open the folder `meridia-port-windows-app` and double-click **PortBuild** (Windows may hide the `.exe` ending).
Do not use the green **Code** button on this page for the app: that downloads the Unreal project, which has no `PortBuild.exe`.

Building a container port, from seabed survey to working terminal, in six phases you can switch between.
Real time, made with Unreal Engine 5.6.1.

![Working quay](docs/quay.jpg)

## Run it on a work PC, no admin rights needed

1. [Download the app](https://github.com/sunilkv009-coder/meridia-port/archive/refs/heads/windows-app.zip) (about 400 MB, no GitHub login needed).
2. Right-click the zip, choose **Properties**, tick **Unblock** if it is there, then **OK**.
3. Right-click it again, choose **Extract All**, and pick a short path such as `Documents`.
4. Open the extracted folder and run **PortBuild.exe**.

Keep all the files together, and do not run it from inside the zip.

Nothing is installed. The Microsoft runtime files it needs are in the folder, it asks for no elevation, it opens no
network ports, and it saves its settings only in `%LOCALAPPDATA%\PortBuild`.
To remove it, delete that folder and the one you extracted.

The first run prepares graphics for that PC. A message at the top counts down and it may stutter until it finishes.

### If it does not start

| What you see | What it means |
|---|---|
| "Failed to open descriptor ... PortBuild.uproject" | Some files are missing, or it was run from inside the zip. Extract the whole zip again and run `PortBuild.exe` from the extracted folder. |
| "Windows protected your PC" | The app is not code-signed. If **More info > Run anyway** is offered, use it. |
| "Blocked by your administrator" / no option to run | Company policy (AppLocker, WDAC, Smart App Control) allows only approved programs. No app can bypass that: ask IT to approve `PortBuild.exe` and `PortBuild-Win64-Shipping.exe`. |
| A message about DirectX 12 or Shader Model 6 | The graphics card or its driver is too old. |
| Black screen or crash in a remote desktop or virtual machine | Those often have no real graphics card. Run it on a physical PC. |

**Needs:** 64-bit Windows 10 (1909 or later) or 11, a DirectX 12 graphics card with Shader Model 6.6, about 1 GB of
free disk. It was tested on one PC, with an RTX 3090. It lowers its own quality when it runs slowly, and **Q** sets quality by hand.

## Controls

| Control | What it does |
|---|---|
| 1 to 6, or the bottom buttons | Change phase |
| Left / Right | Step through the phases |
| Left-hand buttons | Zoom to an area |
| Point at a building, crane or ship | Highlights it and shows its name |
| Click it | Zooms in on it (click an area button to go back) |
| Middle-drag (hold the wheel) | Move around the port |
| Right-drag, mouse wheel | Orbit and zoom |
| T | Tour: visits every area of every phase by itself |
| Q | Quality: best, high, medium, low |
| U | Upscaling: off, balanced, fast. Draws fewer pixels and rebuilds the picture, for more speed on slower PCs |
| H | Hide or show the menu |
| Alt+Enter | Window / full screen |
| Esc | Quit |

## Edit it in Unreal

Get the project with **Code > Download ZIP** (no Git needed), then open `PortBuild56/PortBuild.uproject` in
Unreal Engine **5.6.1**. The compiled editor module is included, so Visual Studio is not needed unless you change the C++.
Installing Unreal Engine itself usually does need admin rights, so on a locked PC ask IT for it, or use the app above.

- **Phases** are variants in `Content/Port/LVS_Port`.
- **Camera and sun for each view** are in the `PortSetup` actor, in the Views list.
- **Movement**: select a crane or vehicle and look for the Port section.
- **Vehicle routes** are in `source/ue56/traffic.json`; `k_traffic.py` puts them in the level.
- **Containers and people** are `PortStack` actors: one mesh drawn many times.

## What is in here

The ready-made app is on the `windows-app` branch. This branch holds:

| Folder | Contents |
|---|---|
| `PortBuild56` | The Unreal 5.6.1 project |
| `source` | Blender and Unreal scripts that generated the models and the level |
| `art` | Model files, textures and the layout data those scripts use |

The scripts use fixed paths under `E:\port_demo`. The larger AI-generated source models are not included; the finished
versions are already in the project.

All company, ship and port names in the scene are invented.
