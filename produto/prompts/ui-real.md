# UI real de hoje (Fase 4)

Agente: `model: "Gemini Helium (Medium)"`, `effort: "medium"`. Saída gravada em `<workspace>/ui-real.md` pelo próprio agente. Os agentes de UI leem esse arquivo inteiro.

```
Collect facts (no opinions) from [N] React repos so a designer can redraw their screens in high fidelity. Repos (fresh clones):
- [caminho do repo de front 1]
- [caminho do repo de front 2]

For each item give file:line plus the exact values (copy texts in Portuguese verbatim, px sizes, colors/tokens, icon names, component names from the design system package). Keep the report under 900 words, as terse bullets. Write the report to [WORKSPACE]/ui-real.md and answer only with that path plus 3 lines of summary.

[repo 1]:
1. Navigation: item labels in order, icon names, the breakpoint where it switches to the mobile bottom bar, side rail width, active-item styling, logo, avatar menu items.
2. Breakpoints in the theme (values) and the theme name and brand color.
3. [Cada tela que o pedido toca ou usa de fundo]: texts, fields, layout, grid columns per breakpoint, expand/collapse.
4. Forms: field labels per section, how edit and save work, success and error texts, read-only field styling.
5. Feedback components in use: toast/snackbar and how it's called, error box (text), skeleton, modal/dialog, empty-state pattern.
6. Page container max-width, page padding, page title font size and weight.

[repo 2]:
7. [Tela de backoffice que o pedido toca]: form fields, select options text, submit text, how a batch result is shown, table columns, actions.
```
