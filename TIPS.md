# Everything Yoru knows

All 201 of his tips, checked against Omarchy 4.6.3.

This page describes Omarchy as it ships. Yoru himself reads your own key
bindings and what you have installed, and keeps quiet about anything that isn't
true on your machine, so he may tell you fewer of these, or your version of one.

Found one that's wrong? Please open an issue. This file is written by
`tools/make-tips.py` from the tips in `yoru.py`, so that is the place to fix it.

## Start with these

The 18 he tells a newcomer first. They are in their own sections below, too.

| | |
|---|---|
| `Super + K` | Every keybinding at once. Add Alt for tmux, Ctrl for Herdr. Nobody memorizes all of them. |
| `Super + Space` | The Omarchy menu. Almost everything starts here, which is the point of it. |
| `Super + Alt + Space` | The app grid, for when you already know what you want. |
| `Super + Escape` | Lock, suspend, hibernate, log out, reboot, shut down. Screensaver, if you want a show. |
| `Super + W` | Close the window. No confirmation dialog. There was never going to be one. |
| `Super + T` | Toggle a window between tiling and floating. Floating is a temporary condition. |
| `Super + F` | Full screen. Super + Alt + F goes full width, which is the one you actually want. |
| `Super + Arrow` | Move focus. Super + Shift + Arrow swaps the two windows. |
| `Super + 1/2/3/4` | Jump to a workspace. Add Shift to bring the window. You will use four of the ten. |
| `Super + Ctrl + N` | Network, Wi-Fi included. A audio, B Bluetooth, D display, P power, X agents. |
| `Print Screen` | Screenshot. Alt + Print Screen records, after asking which audio. Press it again to stop. |
| `Super + C` | Copy. Super + V pastes. They work in the terminal too, which is rarer than you'd think. |
| `Super + Ctrl + T` | Pick a theme. Super + Ctrl + W picks the wallpaper. Beauty motivates, not decorates. |
| `Super + Return` | Terminal. Super + Alt + Return opens it in tmux, which is where you'll end up anyway. |
| `Super + Shift + Return` | Browser. Super + Shift + Alt + B for private. |
| `omarchy update` | Packages, snapshot and migrations in one move. The snapshot is the part that matters. |
| `Super + Shift + a letter` | Launches an app, every letter but I. On a number or arrow, Shift moves the window instead. |
| `Alt` | Usually the same key's variant: private browser, file manager here, a smaller resize. Try it. |

## How the keys are laid out

| | |
|---|---|
| `Super + Shift + a letter` | Launches an app, every letter but I. On a number or arrow, Shift moves the window instead. |
| `Super alone` | Three in four work the window or workspace in front of you. Close, float, focus, full screen. |
| `Super + Ctrl` | Two in three are a panel, a menu or a toggle. Network, Bluetooth, audio, themes, capture. |
| `Alt` | Usually the same key's variant: private browser, file manager here, a smaller resize. Try it. |
| `Super + Ctrl + Alt` | Quick actions. B battery, T time, W weather, D calendar, E world clock, C screenshot. |

## Windows

| | |
|---|---|
| `Super + K` | Every keybinding at once. Add Alt for tmux, Ctrl for Herdr. Nobody memorizes all of them. |
| `Super + Space` | The Omarchy menu. Almost everything starts here, which is the point of it. |
| `Super + Alt + Space` | The app grid, for when you already know what you want. |
| `Super + Escape` | Lock, suspend, hibernate, log out, reboot, shut down. Screensaver, if you want a show. |
| `Alt in the system menu` | Held down, it turns Reboot into Reboot to BIOS. No key to catch at boot. |
| `Super + Ctrl + L` | Lock the screen. The idle timer that does it for you is in shell.json. |
| `Super + W` | Close the window. No confirmation dialog. There was never going to be one. |
| `Ctrl + Alt + Delete` | Closes every window. The nuclear option, kept where you can reach it. |
| `Super + T` | Toggle a window between tiling and floating. Floating is a temporary condition. |
| `Super + J` | Toggle the split between horizontal and vertical. |
| `Super + F` | Full screen. Super + Alt + F goes full width, which is the one you actually want. |
| `Super + Ctrl + F` | Full screen inside the window's own frame. |
| `Super + L` | Cycle this workspace's layout: tiling, floating, scrolling. Alt goes back. |
| `Super + O` | Pop a window out sticky and floating. It follows you everywhere, like me. |
| `Super + M` | Minimize the window to the dock. Click the app there to bring it back. |
| `Super + G` | Group windows into tabs. Super + Alt + G lets one back out again. |
| `Super + Alt + Tab` | Cycle a group. Super + Alt + 1/2/3/4/5 jumps to one. |
| `Super + Ctrl + Left/Right` | Move between the windows inside a tiling group. |
| `Super + Arrow` | Move focus. Super + Shift + Arrow swaps the two windows. |
| `Super + Minus` | Expand window left. Super + Equal shrinks it. |
| `Super + Alt + Minus/Equal` | The same resizing in smaller steps. Ctrl for bigger ones. |
| `Super + Alt + Home` | Save this window's width. Super + Home restores it. |
| `Super + Left Mouse` | Drag the window around. Super + Right Mouse resizes it. |
| `Super + Ctrl + Z` | Zoom into the screen, repeatedly. Ctrl + Alt + Z admits defeat and zooms out. |
| `Super + /` | Step through monitor scaling. Super + Alt + / steps back. |
| `Alt + Tab` | Cycle windows here. Ctrl + Alt + Tab cycles monitors. Old habits, honored. |
| `Super + Backspace` | Toggle transparency. Looks incredible, reads terribly. Use sparingly. |
| `Super + Shift + Backspace` | Toggle window gaps. Gaps are taste, not function. Have taste anyway. |
| `Super + Ctrl + Backspace` | Toggle single-window square aspect. A lone window shouldn't span an ultrawide. |

## Workspaces

| | |
|---|---|
| `Super + 1/2/3/4` | Jump to a workspace. Add Shift to bring the window. You will use four of the ten. |
| `Super + Shift + Alt + 1/2/3/4` | Move a window to a workspace without following it. |
| `Super + Tab` | Next workspace. Shift for previous, Ctrl for the former one. |
| `Super + S` | The scratchpad. Super + Alt + S throws a window in. Where things go to be forgotten. |
| `` Super + ` `` | The key above Tab. A console drops over the workspace. Add Shift to put a window in it. |
| `Super + Scroll Wheel` | Scroll through workspaces. A concession to the mouse. |
| `Super + Shift + Alt + Arrows` | Move workspaces to the monitor in that direction. |
| `Super + Shift + Ctrl + Arrows` | Move the window to the monitor in that direction. |

## Opening apps

| | |
|---|---|
| `Super + Shift + T` | Activity: btop, floating. Super + T tiles it, because everything should tile. |
| `Super + Shift + Q` | Calculator. Super + Ctrl + E is emoji. Both faster than reaching for a phone. |
| `Super + Return` | Terminal. Super + Alt + Return opens it in tmux, which is where you'll end up anyway. |
| `Super + Ctrl + Return` | Herdr, the agent manager, still running from last time. |
| `Super + Shift + Return` | Browser. Super + Shift + Alt + B for private. |
| `Super + Shift + F` | File manager. Add Alt to open it in your terminal's directory. |
| `Super + Shift + N` | Your editor, whichever one Setup &gt; Defaults points at. Super + Shift + O is Obsidian. |
| `Super + Shift + D` | Lazydocker. Every container on the machine in one terminal. |
| `Super + Shift + M` | Spotify. |
| `Super + Shift + Alt + M` | Cliamp. A terminal music player built like Winamp 2, for no reason but joy. |
| `Super + Shift + /` | 1Password. Super + Shift + G is Signal. If it's missing, the key installs it. |
| `Super + Shift + W` | Omawrite. A blank page and nothing else. No ribbon, no assistant, no upsell. |
| `Super + Shift + A` | ChatGPT. Super + Shift + Alt + A is Grok. |
| `Disktree` | Your home folder as a map, biggest blocks first. Mark, review, delete. Always node\_modules. |
| `About` | Fastfetch in a frame. Kernel, uptime, theme and the pleasure of being asked. |
| `Omacut` | Trims a video's length. Built on ffmpeg, minus the ffmpeg. |

## Panels

| | |
|---|---|
| `Super + Ctrl + N` | Network, Wi-Fi included. A audio, B Bluetooth, D display, P power, X agents. |
| `Super + Ctrl + Alt + D` | The calendar panel. Clicking the clock opens it too. |
| `Super + Ctrl + Alt + E` | World clock. |
| `Super + Ctrl + 1-9` | Toggle a bar panel by position, counting from the right section. |
| `Super + Ctrl + H` | Hardware menu. Super + Ctrl + O is the toggle menu. |
| `Super + Ctrl + S` | Share a file with anything on your network running LocalSend. No account, no cloud. |
| `Super + Ctrl + .` | Transcode media without learning a single ffmpeg flag. |

## Notifications

| | |
|---|---|
| `Super + ,` | Act on the latest notification: open it, press its button, or dismiss it. |
| `Super + Alt + ,` | Dismiss the latest notification. Shift instead of Alt dismisses all of them. |
| `Super + Ctrl + ,` | Work the notifications from the keyboard. Add Alt to silence them. |
| `Super + Shift + Alt + ,` | Notification history. What you ignored is still there. |

## Screenshots and recording

| | |
|---|---|
| `Print Screen` | Screenshot. Alt + Print Screen records, after asking which audio. Press it again to stop. |
| `Super + Print Screen` | Color picker. The value goes to the clipboard and nowhere else. |
| `Super + Ctrl + Print Screen` | Reads the text in whatever you select, onto the clipboard. No subscription required. |
| `Super + Ctrl + C` | Capture menu. Add Alt to skip it and take the shot, no Print Screen key needed. |
| `Super + Alt + [` | Shrinks the webcam overlay while recording. ] grows it. |

## Clipboard

| | |
|---|---|
| `Super + C` | Copy. Super + V pastes. They work in the terminal too, which is rarer than you'd think. |
| `Super + X` | Cut — the one that doesn't work in the terminal. |
| `Super + A` | Select all, in any app that has a select all. |
| `Super + Ctrl + V` | Clipboard history, images included. Type to search it. |

## Toggles

| | |
|---|---|
| `omarchy toggle nightlight` | Nightlight. Super + Ctrl + O has it too. It is later than you think. |
| `Super + Ctrl + I` | Stay awake: no idle lock, no screensaver. The bar shows it's on. Press it again to idle. |
| `Super + Ctrl + Delete` | Laptop display on and off. Add Alt to mirror it. |
| `Shift + Mute` | Next audio output. Shift + Play switches media source. |
| `Alt + Play` | Next track. Alt + Shift + Play goes back. |
| `Alt + Brightness Up/Down` | One percent at a time, for the perfectionists. Shift jumps to the extremes. |

## Reminders

| | |
|---|---|
| `Super + Ctrl + R` | Set a reminder. Ctrl + Alt + R sees all, Ctrl + Shift + R clears. |
| `Super + Ctrl + Alt + T` | Time as a notification. B is battery. W toggles the weather panel. |

## Emoji and symbols

| | |
|---|---|
| `Shift + CapsLock M S` | A smile. M H a heart, M Y a thumbs up. |
| `Shift + CapsLock Space Space` | An em dash. Space N your name, Space E your email. Small mercies, daily. |

## Themes and looks

| | |
|---|---|
| `Super + Ctrl + T` | Pick a theme. Super + Ctrl + W picks the wallpaper. Beauty motivates, not decorates. |
| `Super + Shift + Space` | Toggle the top bar. Nothing up there was ever that urgent. |
| `Super + Ctrl + Alt + F` | Hides the bar and the gaps together. Press it again and they come back. |
| `~/.config/omarchy/backgrounds` | Extras go in the subfolder named for the theme, like /nord. |
| `A theme` | Restyles the desktop, terminal, Neovim, btop, the browser and the shell. All of it, at once. |
| `Obsidian` | Follows the theme too — pick Omarchy once in Appearance &gt; Themes and it stays current. |

## Setup and installing

| | |
|---|---|
| `Setup > Defaults > Dictation` | Pick an engine and Alt + Space dictates. Or hold Right Alt and talk. |
| `Install > Editor` | VSCode, Zed, Sublime Text, Helix, Vim or Emacs. Plain and Neovim are already here. |
| `Install > Package` | Anything in Arch. Install &gt; AUR when it isn't in the main repos. |
| `Install > TUI` | Give a terminal program a name and an icon and it's an app. That's all an app ever was. |
| `Install > Web App` | A URL with a name and an icon. Most desktop apps are this wearing a costume. |
| `Setup > Defaults` | Browser, terminal, editor, dictation. Chosen once, obeyed everywhere. A kindness. |
| `Setup > Input` | Keyboard layout, mouse, trackpad — or ~/.config/hypr/input.lua. |
| `Dual boot` | Quattro installs into free space beside Windows, LUKS and all. |

## Config files

| | |
|---|---|
| `~/.config` | Your files, for your changes. This half of the system is yours and always will be. |
| `/usr/share/omarchy` | Omarchy's own files. Override in ~/.config. Look, don't touch. |
| `~/.config/hypr/bindings.lua` | Your keybindings. o.bind adds one. o.rebind replaces a default. |
| `~/.config/hypr/monitors.lua` | Monitors, resolution and position. looknfeel.lua does gaps and borders. |
| `~/.config/hypr/autostart.lua` | o.launch\_on\_start("thing") starts it with your session. |
| `~/.config/omarchy/shell.json` | Bar position, widgets, screensaver and idle timings. |
| `~/.config/foot/foot.ini` | Foot's config. Foot is the terminal Omarchy ships as the default. |
| `~/.bashrc` | Your aliases, functions and exports. Never overwritten by an update. Ever. |
| `~/.config/omarchy/hooks` | Scripts in &lt;event&gt;.d/ run on post-boot, post-update, theme-set. |
| `omarchy-menu.jsonc` | In ~/.config/omarchy/extensions — adds your own rows to the menu. |
| `omarchy menu keybindings --print` | Prints every current binding with its description. |
| `~/.config/omarchy/themed` | Drop a name.tpl there and it's regenerated on every theme switch. |
| `~/.XCompose` | Your quick emoji and name/email autocompletes. |

## Updates and snapshots

| | |
|---|---|
| `pacman -Syu` | Omarchy stops you. You'd skip the snapshot, the migrations and the configs, all at once. |
| `Snapshots` | Taken before every update. If it goes wrong, boot the one from before. Courage, bottled. |
| `omarchy-snapshot create` | Take one yourself before doing something brave. Bravery is cheaper with a rollback. |
| `omarchy-snapshot restore` | Restores the root filesystem. /home and ~/.config are left alone. |
| `omarchy-boot-backend` | New installs boot with systemd-boot, older ones with Limine. This says which you have. |
| `Space at boot` | On systemd-boot, held down, it lists every snapshot. On Limine, press any key. |
| `omarchy-reinstall` | Last resort. Default configs and packages back. No shame in it. |
| `Update > Config` | Reverts the configs you've made a mess of, without the full reinstall. |
| `Update > Firmware` | BIOS, SSD and dock firmware, fetched and installed from here. |
| `#omarchy-help` | The Discord, via omarchy.org/discord. Bring your omarchy-debug output, not vibes. |

## When something is wrong

| | |
|---|---|
| `Update > Hardware` | Restart Wi-Fi, Bluetooth, audio or the trackpad before you restart the machine. |
| `GDK_SCALE` | Apps too big? They assume a 2x display until you pick a scale in Super + Ctrl + D. |
| `Shift + CapsLock` | The compose key. CapsLock on its own is just CapsLock again. |
| `Ctrl + Minus` | Shrinks Spotify's oversized UI. Ctrl + Plus goes the other way. |
| `omarchy audio tuning status` | Tells you if a laptop speaker correction is on. Add off to stop it. |
| `Locked out` | Ten wrong passwords cost two minutes. Or Ctrl + Alt + F2, then faillock --reset --user. |

## The omarchy command

| | |
|---|---|
| `omarchy` | The command center. Run it bare to see every group. It will not judge you for looking. |
| `omarchy update` | Packages, snapshot and migrations in one move. The snapshot is the part that matters. |
| `omarchy theme list` | Then omarchy theme set &lt;name&gt;. omarchy font list does fonts. |
| `omarchy commands --all` | Every subcommand there is. --json if something else is reading. |
| `omarchy-debug` | One log with all a helper needs. --print to read it. Hyphenated; the spaced form can fail. |
| `omarchy-restart-xcompose` | Run it after editing ~/.XCompose or nothing changes. |

## Shell tools

| | |
|---|---|
| `ff` | fzf with a preview. Fuzzy find any file below you. Faster than remembering where it is. |
| `Ctrl + R` | fzf through your command history. |
| `cd oma` | Zoxide remembers where you've been. Half a name will do. Type less. |
| `rg <pattern> <path>` | ripgrep. Searches inside the files, not just their names. |
| `man zoxide` | The full story, when the alias stops being enough. man fzf too. |
| `compress [file/dir]` | A tar.gz without the flag archaeology. decompress unpacks it. |
| `iso2sd [image.iso]` | A bootable drive, with the target picked interactively. There's no dd flag to get wrong. |
| `format-drive` | Run it bare to list drives. Give it a drive and a name and it erases everything on it. |
| `ga [branch]` | A worktree and branch beside the repo, and jumps you in. gd deletes both, uncommitted or not. |
| `rsw [source] [destination]` | Rsyncs on every change, remote host and all. lsw lists, dsw stops. |
| `fip nyc-dev 3000` | Forwards a remote port to localhost over SSH. dip drops it, lip lists. |
| `ssh` | Wrapped — it cleans up and reconnects when the link drops. Ctrl + C still means stop. |

## Terminal

| | |
|---|---|
| `Foot` | Omarchy's default terminal. No native tabs or splits, by design — that's tmux's job. |
| `Install > Terminal` | Foot, Alacritty, Ghostty or Kitty. The last three have native tabs and splits. |
| `Setup > Defaults > Terminal` | Switches between the ones you've installed. Super + Return follows. |

## Ghostty

| | |
|---|---|
| `Ctrl + Shift + E` | New split below. Ctrl + Shift + O splits beside. |
| `Ctrl + Shift + T` | New tab. Ctrl + Shift + Arrows moves between them. |
| `Super + Ctrl + Shift + Arrows` | Resize a split by 10 lines. Add Alt for 100. |
| `Shift + Pg Up/Down` | Scroll the history. Ctrl + Left mouse opens a link. |

## tmux

| | |
|---|---|
| `Ctrl + Space` | The prefix. Prefix + v splits beside, prefix + h below. |
| `Alt + Enter` | Splits below with no prefix. Alt + Escape kills a pane. |
| `Ctrl + Alt + Arrows` | Move between panes. Add Shift to resize. |
| `Prefix + z` | Zoom a pane full screen. Same keys back out. |
| `Prefix + c` | New window. k kills, r renames, Alt + 1-9 jumps. |
| `Prefix + d` | Detach. It all keeps running. Prefix + s lists what you left behind. |
| `Prefix + [` | Copy mode. v begins the selection, y takes it. |
| `Prefix + ?` | Every tmux binding. Prefix + q reloads the config. |
| `tdl c` | Editor, agent and terminal. tdl c cx runs two agents at once. |
| `tds` | A square: Neovim, a live diff, a terminal and OpenCode. Needs Hunk, from Install &gt; CLI. |
| `tdlm` | A tdl window for every subdirectory. Alt + 1/2/3 walks them. |
| `tsl [count] [command]` | A grid of panes all running the same thing. Built for agents, works for anything. |

## Herdr

| | |
|---|---|
| `Super + Ctrl + Return` | Herdr. Same Ctrl + Space prefix, and it survives detaching. |
| `hdl` | The tmux layouts again, for Herdr. hds, hdlm and hsl too. |

## Coding agents

| | |
|---|---|
| `Super + Shift + Ctrl + A` | Launches your default agent in its own window, starting in ~/Work. |
| `omarchy default agent` | Add a name to set yours. Or star one in the agents panel, Super + Ctrl + X. |
| `a` | Your default agent, inline. cx is Claude Code, cy Codex, if installed. None stops to ask. |
| `omarchy agent prompt` | Sends it straight into a task, unattended. Mean what you type. |
| `The agents icon` | Left click for usage and accounts, right click to launch, middle click to refresh. |
| `A crash notification` | Click it and your agent is handed the core dump to explain. |
| `omarchy crash mute` | Add a program's name and its crashes stop notifying you. Add off to undo it. |
| `Agent skills` | Omarchy ships seven. They teach your agent themes, plugins, apps, games and crashes. |
| `Agent theming` | Claude Code, Pi, OpenCode and Hermes follow your Omarchy theme. |
| `Local models` | The + in the agents panel lists every coding model this machine can run, best one first. |

## Neovim

| | |
|---|---|
| `Space` | The leader. Press it and wait — every option explains itself. Start here when lost. |
| `Space Space` | Fuzzy find a file. Space S G greps their contents with a preview. |
| `Space E` | Toggle the file tree. Ctrl + W W hops between it and the editor. |
| `Space G G` | lazygit, floating, from the current directory. |
| `Shift + H` | Left through the open tabs. Shift + L right, Space B D closes. |
| `Space B O` | Close every tab but this one. Space U W toggles soft wrap. |
| `?` | In the file tree, lists every command it has. |
| `Ctrl + Left/Right Arrow` | Narrows or widens the focused window, two columns a press. The sidebar, or any split. |
| `n` | The alias for nvim. n myfile.txt opens just that one. |
| `sudoedit` | Edit root-owned files in your own editor, with your own config. |
| `lazyvim.org/keymaps` | Everything LazyVim binds, on one page. Bookmark it, you'll be back. |

## Git

| | |
|---|---|
| `Tab` | Moves between lazygit's panes. Space stages, c commits, ? lists all. |
| `gh auth login` | Then gh repo clone org/repo reaches your private repositories. |

## Docker

| | |
|---|---|
| `s` | Stops a container in lazydocker. r restarts, ? lists everything. |
| `Install > Development > Docker DB` | The common databases, configured for local work. |

## btop

| | |
|---|---|
| `Super + T` | Activity opens floating. This tiles it like anything else. |

## Files

| | |
|---|---|
| `Ctrl + L` | Go to a path. Backspace goes up a folder. |
| `Space` | Preview the file; arrows walk through the rest. |

## Browser

| | |
|---|---|
| `Alt + Shift + L` | Copy the current URL, from a web app or the browser itself. |
| `Alt + Shift + D` | Download the video on this page to ~/Videos. |
| `Install > Web App` | Turns a URL into a launcher. Log in with a real browser first. |
