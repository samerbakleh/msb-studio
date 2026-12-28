<div align="center">

# MSB Studio

**One window that changes how your whole GNOME desktop looks.**
Themes, window animations, boot screens, terminal prompts, live stats, and a heat page for the laptop.

[اقرأ الدليل بالعربي](README.ar.md)

![MSB Studio](docs/themes.png)

</div>

## What it does

| | |
| --- | --- |
| **Looks** | One click changes everything together: theme, wallpaper, effects, prompt. Save your own. |
| **Themes** | 26 built in, with Catppuccin, Dracula, Nord, Gruvbox, Tokyo Night, Rosé Pine and other favourites in their own terminal colours. Make one from a single colour or from your wallpaper. Colours the bar, menus, apps, icons and the terminal. |
| **Wallpapers** | Your own pictures, 14 kinds of drawings in the colours of any theme at 4K, and a search on wallhaven.cc. |
| **Motion packs** | One click changes how everything moves: Mac, iPhone, Windows 11, Windows 7, Android, KDE, Hyprland or Galaxy. |
| **Minimize effects** | 8 effects that fly into the app's own icon in the dock, like the Mac's genie. You can call a window back halfway. |
| **Smooth desktop** | Softer maximizing, workspaces and menus, jelly windows, and icons that jump while their app starts. |
| **Window animations** | 32 shader effects for opening and closing windows. Hover a card to watch it. |
| **Full screen effects** | Matrix rain, tunnel, radar and more, on a shortcut. |
| **Boot screens** | 13 GRUB designs, photographed in a small virtual machine before you install one. |
| **Terminal** | Colours and 14 prompts with git status, or write your own. |
| **Discover** | The icons, cursors, fonts, extensions, boot themes and terminal tools that people use most, with a button to install or open each one. |
| **Top bar** | Network speed, CPU, memory, data used today, and alerts for heat, memory and battery. |
| **Device page** | Live heat, speed, fan and battery. Power mode, processor speed limit, charge limit. |
| **Import** | Drop a file or paste a link: GL Transitions, Shadertoy code, GRUB themes, iTerm2 and Windows Terminal colours, icons, cursors, fonts. |

Every change has an undo button, and uninstalling puts your old desktop back.

| | |
| --- | --- |
| ![Wallpapers](docs/wallpapers.png) | ![Discover](docs/discover.png) |
| ![Animations](docs/animations.png) | ![Boot screens](docs/grub.png) |
| ![Device](docs/device.png) | ![Rain](docs/rain.png) |

> The window itself is in Levantine Arabic. The `deck` command and this guide are in English.

## Requirements

- **GNOME 50.** The bar and the animations are a GNOME Shell extension, and it is made for this version.
- Developed and used on **Ubuntu 26.04**. Other systems with GNOME 50 may work, but have not been tried.

On Ubuntu:

```bash
sudo apt install git libglib2.0-bin dconf-cli librsvg2-bin fontconfig pkexec python3-gi python3-gi-cairo python3-pil python3-numpy gir1.2-adw-1
```

Optional, to see boot screens before installing them:

```bash
sudo apt install grub2-common grub-pc-bin qemu-system-x86 xorriso
```

## Install

```bash
git clone https://github.com/samerbakleh/msb-studio.git
cd msb-studio
./install.sh --terminal --font
```

Then **log out and in again**. GNOME loads new extensions only at login.

| Option | What it adds |
| --- | --- |
| `--terminal` | The prompt, greeting and history settings in new Bash terminals. It adds one line to `~/.bashrc`. Without it, choosing a prompt has no effect. |
| `--font` | Downloads JetBrainsMono Nerd Font (7 MB) from its GitHub page and checks its checksum. The bar and the prompt symbols need it. |

It installs for your user only and never asks for a password. If something is missing, it prints the command that installs it.

## Use

Open **MSB Studio** from the applications, press **Super+F12**, or run `msb-studio`. Start with the first page (إطلالات كاملة) and click a look.

| Shortcut | |
| --- | --- |
| `Super+F9` | Next theme |
| `Super+F10` | Full screen effect, any key stops it |
| `Super+F11` | Next look |
| `Super+F12` | Open the studio |

They can be changed on the shortcuts page (الاختصارات).

### From the terminal

```bash
deck list theme          # what is in the library
deck theme matrix        # use it
deck theme '#ff8800'     # a theme from one colour
deck colours             # a theme from the current wallpaper
deck open portal         # effect for opening windows
deck add FILE_OR_LINK    # import something
deck save my-look        # keep the desktop as it is now
```

`deck` alone lists everything, including a few toys.

### What asks for your password

Only three things, and only when you press their button. The first two can be undone from the same page.

| | What it changes |
| --- | --- |
| Installing a boot screen | `/etc/default/grub`, `/boot/grub/grub.cfg` and one folder in `/usr/share/grub/themes`. The new menu is checked before it replaces the old one. |
| Processor and battery limits | The values in `/sys`, and a small startup service that sets them again after a restart. |
| Installing something from Discover | One package from your system's own software sources, with `apt`. The button shows its download size. |

The speed limit needs an Intel processor with `intel_pstate`. The fan controls need an MSI laptop with the `msi_ec` driver. The page hides limits that your laptop does not have.

### What goes to the internet

Nothing by itself, except one ping to `1.1.1.1` that the bar uses to show the delay. The wallpaper search sends your search words to wallhaven.cc when you open **من النت** on the wallpaper page. It only asks for pictures marked safe for everybody. The pictures belong to their owners: each card's menu opens its page. Links you import, and the install buttons on the discover page, download what you chose.

## Update

```bash
cd msb-studio
git pull
./install.sh
```

Log out and in again. What you made or imported stays.

## Uninstall

```bash
~/.local/share/msb-studio/uninstall.sh
```

This puts back the settings and files from before the first installation. Add `--dry-run` to only see the list. Your library in `~/.local/share/msb-studio-library`, the wallpapers, and shortcuts you changed on the shortcuts page stay as they are.

## Problems

| | |
| --- | --- |
| No live stats in the bar, no animations | Log out and in. Then check `gnome-extensions info msb-studio@local`. |
| `deck: command not found` | `~/.local/bin` is not in your `PATH` yet. Logging in again fixes it on Ubuntu. |
| Squares instead of symbols | Run `./install.sh --font`. |
| The prompt does not change | Run `./install.sh --terminal` and open a new terminal. |
| Window buttons do not change in an app that is open | Restart that app. |
| A boot screen has no picture | Install the optional packages above. |

## Make your own

Use the **+** button on any page, or put a file in `~/.local/share/msb-studio-library/` under `themes/`, `animations/`, `minimize/`, `motions/`, `screens/`, `prompts/`, `buttons/` or `looks/`. Copy one from [`builtin/`](builtin) as a start.

A theme is four colours:

```json
{
  "title": "Orange",
  "accent": "#FF8800",
  "second": "#00FF88",
  "surface": "#101820",
  "text": "#FFFFFF"
}
```

## Code

| | |
| --- | --- |
| `studio/` | The app: Python, GTK 4, libadwaita |
| `extension/` | The GNOME Shell extension: bar, animations, alerts |
| `builtin/` | The library that ships with it |
| `device.sh`, `grub-install.sh` | The only parts that run with the password |
| `tests/` | `tests/run.sh` runs everything in a throwaway home folder |

Imported files are treated as untrusted: archives cannot write outside their folder, scripts inside GRUB themes are left behind, and looks can change only a fixed list of settings.

## License

[MIT](LICENSE)
