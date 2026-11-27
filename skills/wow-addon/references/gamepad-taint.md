# Forever's controller UI and taint: what's safe

For addons played in WoW: Forever's built-in controller UI. The taint model below holds for every
flavour; the controller-UI parts are Forever's.

Forever's controller UI (the `Blizzard_Gamepad*` addons, `GamepadMode.FrameControlsManager`,
`SmartNavigation`, the binding stack) runs a lot of plain Lua that later makes protected calls -
`SetPreferredGamepadInteractTarget` (the interact icon), `TargetNearestEnemy` (RB), casting from the
crossbar. When anything the addon wrote, or any code the addon ran, is read on that path, the game blocks
the call and blames the addon ("<Addon> has been blocked from an action only available to the Blizzard UI")
for the rest of the session. Each rule below came from such a block.

## The model in one paragraph

Code an addon runs is "tainted"; a value written while tainted stays tainted, and secure code that reads
it becomes tainted from then on (until it returns to C). Calling an addon function from secure code
taints the rest of that call too. `securecall`, `securecallfunction`, `secureexecuterange` and
`TriggerEvent` do NOT clean taint. What does isolate: Blizzard's `SecureHelper:WrapFunction` entry points
(they run the call through a secure attribute) and `SecureHelper:SetSecureValue`, and attributes
(`SetAttribute` values read back clean). `hooksecurefunc` hooks run after the original without tainting it.

## Safe entry points (wrapped - fine out of combat; in combat they refuse and say "Interface action failed")

- `GamepadMode.FrameControlsManager:HandlePopupShown(frame)` / `:HandlePopupHide(frame)` / `:FrameShown` /
  `:FrameHidden` - make the addon's own window part of the controller UI (focus, LT/RT, B). Check the
  manager's `shownFrames` list afterwards: a refused call returns nothing.
- `SmartNavigation:RefreshButtonGroups(frame)` - re-list a window's buttons after showing / hiding some.
- `SmartNavigation:SetTargetButtonForFrame(frame, button)` then `(frame, nil)` - put the D-pad cursor on a
  button (clear the target after, or the cursor returns there later).
- `SmartNavigation_AddJumpNavigationOverride(button, SMART_NAV_INPUT_DIRECTION.UP, target)` - D-pad rows
  (`true` as the target = nowhere).
- Wrap each in `pcall` and skip them in combat (`InCombatLockdown()`).

## Never

- **Open a Blizzard Menu** (a dropdown's list, a context menu) from addon code. `MenuProxy.OnShow/OnClose`
  in FrameControlsManager run SuspendFrame/UnsuspendFrame unwrapped; the footer bindings get re-pushed
  tainted and the interact icon / RB targeting block until `/reload`. A dropdown-looking control can keep
  Blizzard's template (`SettingsDropdownWithButtonsTemplate`) if its `OpenMenu` and `OnSmartNavClick` just
  pick the next value.
- **Use the vertical Settings list API** (`Settings.RegisterAddOnSetting` + `CreateCheckbox` /
  `CreateSlider` / `CreateDropdown`) for options. The panel keeps the addon's control data and calls the
  addon's functions unguarded; its OnHide then saves key bindings - blocked. Use a canvas page:
  `Settings.RegisterCanvasLayoutCategory(frame, name)` + `Settings.RegisterAddOnCategory`, own controls,
  `OnRefresh` / `OnDefault`, no `OnShow`. For D-pad navigation of a canvas page, call
  `SmartNavigation:RefreshButtonGroups()` when it comes into view (SmartNavigation lists buttons when the
  panel opens; a canvas page is only re-parented in, so its buttons are missed). `/gk`-style commands print
  where the options are instead of `Settings.OpenToCategory`.
- **Type into Blizzard's text boxes** (`SetText`) unless their handlers were read and only redraw / read
  the box: their `OnTextChanged` runs as the addon (the bag search fired a synchronous event whose
  listeners reached the action bar; the Options search stored text read on its close, before
  SaveBindings). Tell whose a box is with `issecurevariable(globalName)` on the first named frame up, else
  `region:GetSourceLocation()` (Blizzard's files are under `Interface/AddOns/Blizzard_`). `issecurevalue`
  on a value the addon read is always false - useless for this.
- **Write into Blizzard's tables or frames** (`GamepadMainActionBarFrame`, PageUnit, radial segments,
  StaticPopupDialogs used by the controller UI) - listen with `hooksecurefunc` / callback registries only.
- **Write into the chat box** (`SetText`, `SetFocus`, chat type setters) - send chat through a secure
  macro button instead (`SecureActionButtonTemplate`, `type = "macro"`, `macrotext` set in PreClick).
- **Click a secure button from addon code** (`button:Click()`) - its secure action then runs as the addon.
- **Give the user a `/run` that writes into or calls methods on Blizzard frames** - `/run` executes forced
  insecure (`*** ForceTaint_Strong ***`). Read-only diagnostics only.
- **Make a text box with a bare `CreateFrame("EditBox")`**: it's shown with auto-focus on and swallows
  every real-keyboard key from login. `SetAutoFocus(false)` and create it under a hidden parent.

## Secure buttons and combat

- Protected actions (cast, macro, target, press a Blizzard button) go through `SecureActionButtonTemplate`
  buttons: `type = "macro"` + `macrotext`, or `type = "click"` + `clickbutton` (presses a Blizzard button
  securely). Set the attributes in `PreClick` (out of combat), reset them in `PostClick`.
- In combat: no showing / hiding / moving / sizing / re-layering protected frames or frames that contain
  them, no `SetAttribute` on them, no override bindings, no wrapped entry points. Close the addon's window
  at `PLAYER_REGEN_DISABLED` (lockdown starts just after that event, so changes are still allowed in it),
  and catch up at `PLAYER_REGEN_ENABLED` (retry a hide Blizzard refused, re-take bindings).
- Override bindings (`SetOverrideBindingClick(owner, true, key, buttonName)`) are how the controller UI
  binds its own buttons; the latest priority binding wins, so re-bind when it binds over yours (post-hook
  `SetOverrideBinding(Click)`), and clear yours as soon as your window loses the controller.

## Diagnosing a block

- `/console taintLog 1` (2 for more), reproduce, read `<gameDir>/Logs/taint.log` before any `/reload` (the
  log restarts on every UI load). Each block logs the full call stack of the blocked call; "Execution
  tainted by X while reading Y" lines say what was read.
- "Interface action failed because of an AddOn" with no addon named, and nothing in taint.log, is often a
  Lua-side refusal (`SecureHelper` / `SmartNavigation` checking `issecure()`), and may not be this addon:
  other addons taint plenty. Have the addon print its own message from `ADDON_ACTION_BLOCKED` /
  `ADDON_ACTION_FORBIDDEN` when the blamed addon is itself, with what it last did.
- `/run SmartNavigationDebug:Show()` shows SmartNavigation's debug overlay.
