# <picture><source type="image/svg+xml" srcset="assets/herosideui.svg">![HeroSideUI][cover]</picture>

<!-- markdownlint-configure-file
{ "MD033": { "allowed_elements": ["p","strong","img","br","sub","a",
  "picture","source","details","summary"] } }
-->

<p align="center">
  <strong>HeroSideUI</strong> oferece 61 famílias de componentes para
  aplicativos de desktop em Python com PySide6.
</p>

<p align="center">
  <a
    href="https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/pyproject.toml"><img
    alt="HeroSideUI · main"
    src="https://img.shields.io/badge/dynamic/toml?url=https%3A%2F%2Fraw.githubusercontent.com%2FLingChen-tsjmdlc%2FHeroSideUI%2Fmain%2Fpyproject.toml&amp;query=%24.project.version&amp;label=main&amp;color=0072F5&amp;logo=github&amp;logoColor=white"></a>
  <a
    href="https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/pyproject.toml"><img
    alt="Python 3.10–3.14"
    src="https://img.shields.io/badge/Python-3.10%E2%80%933.14-blue?style=flat&amp;color=0072F5&amp;logo=python&amp;logoColor=white"></a>
  <a
    href="https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/pyproject.toml"><img
    alt="PySide6 Essentials 6.11+"
    src="https://img.shields.io/badge/PySide6-6.11%2B-blue?style=flat&amp;color=0072F5&amp;logo=qt&amp;logoColor=white"></a>
  <a
    href="https://github.com/LingChen-tsjmdlc/HeroSideUI/actions/workflows/ci.yml"><img
    alt="CI"
    src="https://img.shields.io/github/actions/workflow/status/LingChen-tsjmdlc/HeroSideUI/ci.yml?branch=main&amp;label=CI&amp;logo=githubactions&amp;logoColor=white"></a>
  <a
    href="https://github.com/LingChen-tsjmdlc/HeroSideUI/blob/main/LICENSE"><img
    alt="MIT"
    src="https://img.shields.io/github/license/LingChen-tsjmdlc/HeroSideUI?label=license&amp;color=0072F5&amp;logo=opensourceinitiative&amp;logoColor=white"></a>
  <br>
  <sub>
    <a href="../../README.md">English</a> ·
    <a href="README.zh-CN.md">简体中文</a> ·
    <a href="README.ja.md">日本語</a> ·
    <a href="README.ko.md">한국어</a> ·
    <a href="README.es.md">Español</a> ·
    <a href="README.fr.md">Français</a> ·
    <a href="README.de.md">Deutsch</a> ·
    <a href="README.ru.md">Русский</a> ·
    <strong>Português (BR)</strong>
  </sub>
</p>

## Por que usar o HeroSideUI?

O HeroSideUI traz o design do HeroUI v2 para o Qt Widgets. Troque um único
botão em um aplicativo PySide6 existente ou use o mesmo design da tela de
abertura à bandeja do sistema.

- **Adoção gradual** — Os componentes do HeroSideUI e os widgets do Qt podem
  dividir o mesmo layout. Os sinais, os slots e o loop de eventos do
  aplicativo continuam em uso.
- **Composição flexível** — Coloque o campo de busca na barra de título com
  `Window.set_center()`. Os cartões e controles de mídia também aceitam seus
  próprios `QWidget`.
- **Design consistente** — Defina cores, fontes e raios uma vez. O tema pode
  acompanhar o sistema. Rótulos flutuantes, marcas de seleção e abas já têm
  animações.
- **Interações de desktop** — O mesmo `ContextMenu` pode ser aberto com o botão
  direito ou como uma barra flutuante que mantém o texto selecionado.
- **Controle da seleção** — `Select` e `Tree` podem gerenciar a seleção ou
  deixar o controle a cargo do aplicativo.
- **Mídia opcional** — A base usa PySide6 Essentials. A opção `media` inclui o
  Qt Multimedia para reprodução de áudio e vídeo.

## Início rápido

1. **Instale o HeroSideUI com Git**

   ```bash
   pip install git+https://github.com/LingChen-tsjmdlc/HeroSideUI.git@main
   ```

2. **Crie o arquivo `main.py`**

   ```python
   from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
   from hero_side_ui import Button, HeroSideUIProvider, ThemeProvider

   app = QApplication([])
   HeroSideUIProvider.setup(app, theme="auto")

   window = QWidget()
   layout = QVBoxLayout(window)
   button = Button("Alternar tema", color="default")
   button.clicked.connect(ThemeProvider.instance().toggle)
   layout.addWidget(button)
   window.show()
   app.exec()
   ```

3. **Execute `python main.py`.**
   Clique em **Alternar tema** para mudar entre os modos claro e escuro.

## Catálogo de componentes

- **Janelas e desktop**　[`Window`][Window] · [`SplashScreen`][SplashScreen] ·
  [`MenuBar`][MenuBar] · [`SystemTray`][SystemTray] ·
  [`ShortcutEditor`][ShortcutEditor] · [`Kbd`][Kbd] ·
  [`ThemeSwitcher`][ThemeSwitcher]
- **Navegação e menus**　[`Breadcrumbs`][Breadcrumbs] · [`Link`][Link] ·
  [`Tabs`][Tabs] · [`Dropdown`][Dropdown] · [`ContextMenu`][ContextMenu] ·
  [`Pagination`][Pagination]
- **Layout**　[`Card`][Card] · [`Accordion`][Accordion] ·
  [`SplitView`][SplitView] · [`FlowLayout`][FlowLayout] ·
  [`ScrollShadow`][ScrollShadow] · [`Divider`][Divider] · [`Spacer`][Spacer]
- **Formulários e seleção**　[`Button`][Button] · [`ButtonGroup`][ButtonGroup] ·
  [`Input`][Input] · [`NumberInput`][NumberInput] · [`InputOtp`][InputOtp] ·
  [`Textarea`][Textarea] · [`Select`][Select] ·
  [`Autocomplete`][Autocomplete] · [`Listbox`][Listbox] ·
  [`Checkbox`][Checkbox] · [`CheckboxGroup`][CheckboxGroup] ·
  [`Radio`][Radio] · [`RadioGroup`][RadioGroup] · [`Switch`][Switch] ·
  [`Slider`][Slider]
- **Data e hora**　[`Calendar`][Calendar] · [`RangeCalendar`][RangeCalendar] ·
  [`DatePicker`][DatePicker] · [`DateRangePicker`][DateRangePicker] ·
  [`DateInput`][DateInput] · [`TimeInput`][TimeInput]
- **Dados e conteúdo**　[`Table`][Table] · [`Tree`][Tree] · [`Text`][Text] ·
  [`Avatar`][Avatar] · [`AvatarGroup`][AvatarGroup] · [`Badge`][Badge] ·
  [`Chip`][Chip] · [`Icon`][Icon] · [`Markdown`][Markdown] ·
  [`CodeBlock`][CodeBlock] · [`CodeEditor`][CodeEditor]
- **Cores e mídia**　[`ColorPalette`][ColorPalette] ·
  [`ColorPicker`][ColorPicker] · [`ScreenColorPicker`][ScreenColorPicker] ·
  [`Image`][Image] · [`Carousel`][Carousel] · [`AudioPlayer`][AudioPlayer] ·
  [`VideoPlayer`][VideoPlayer]
- **Sobreposições**　[`Dialog`][Dialog] · [`Drawer`][Drawer] ·
  [`Popover`][Popover] · [`Tooltip`][Tooltip]
- **Avisos e indicadores de estado**　[`Alert`][Alert] ·
  [`Progress`][Progress] · [`CircularProgress`][CircularProgress] ·
  [`Spinner`][Spinner] · [`Skeleton`][Skeleton] · [`Toast`][Toast]

## Dos componentes ao aplicativo de desktop

### Demonstração · Gerenciamento de tarefas

Este aplicativo em PySide6 usa componentes do HeroSideUI na tela de abertura e
na janela principal. O campo de busca na barra de título, a tabela de tarefas,
o formulário de edição e as caixas de diálogo compartilham o mesmo tema e
alternam juntos entre os modos claro e escuro.

<picture>
  <source media="(prefers-color-scheme: dark)"
    srcset="assets/workspace-dark.webp">
  <img
    src="assets/workspace-light.webp"
    alt="Gerenciador de tarefas nos modos claro e escuro, com lista de
      tarefas, painel de detalhes e caixa de diálogo para criar uma tarefa">
</picture>

## Documentação e contribuições

Os guias dos componentes descrevem os valores padrão, os sinais e as
interações pelo teclado. A [personalização do tema][custom] abrange os ajustes
globais do aplicativo. O guia dos [modos claro e escuro][modes] explica como
integrar widgets personalizados. Os guias estão em chinês simplificado.

Melhorias na documentação e pequenas correções são bem-vindas por meio de pull
requests. As discussões sobre novos componentes e mudanças na API pública
começam em [Issues][issues]. O [guia de contribuição][contribute] traz as
orientações para o envio de alterações.

## Agradecimentos especiais

- [HeroUI][thanks-heroui] — O sistema de design do HeroUI v2 inspirou as
  cores, as formas e as interações do HeroSideUI.
- [Qt / PySide6][thanks-qt] — O Qt Widgets e as interfaces para Python são a
  base dos nossos componentes para desktop.
- [pyside-iconify][thanks-icons] — Permite carregar ícones do Iconify pelo
  nome no Qt e armazená-los no cache local.

Agradecemos a todos que testam o HeroSideUI, relatam problemas ou contribuem
com código e documentação.

## Licença

O HeroSideUI é um projeto independente de código aberto distribuído sob a
[licença MIT][license].
Este projeto não tem vínculo com o projeto HeroUI.

[cover]: assets/herosideui.webp
[Window]: ../components/window.md
[SplashScreen]: ../components/splash_screen.md
[MenuBar]: ../components/menu_bar.md
[SystemTray]: ../components/system_tray.md
[ShortcutEditor]: ../components/shortcut_editor.md
[Kbd]: ../components/kbd.md
[ThemeSwitcher]: ../components/theme_switcher.md
[Breadcrumbs]: ../components/breadcrumbs.md
[Link]: ../components/link.md
[Tabs]: ../components/tabs.md
[Dropdown]: ../components/dropdown.md
[ContextMenu]: ../components/context_menu.md
[Pagination]: ../components/pagination.md
[Card]: ../components/card.md
[Accordion]: ../components/accordion.md
[SplitView]: ../components/split_view.md
[FlowLayout]: ../components/flow_layout.md
[ScrollShadow]: ../components/scroll_shadow.md
[Divider]: ../components/divider.md
[Spacer]: ../components/spacer.md
[Button]: ../components/button.md
[ButtonGroup]: ../components/button.md
[Input]: ../components/input.md
[NumberInput]: ../components/number_input.md
[InputOtp]: ../components/input_otp.md
[Textarea]: ../components/textarea.md
[Select]: ../components/select.md
[Autocomplete]: ../components/autocomplete.md
[Listbox]: ../components/listbox.md
[Checkbox]: ../components/checkbox.md
[CheckboxGroup]: ../components/checkbox.md
[Radio]: ../components/radio.md
[RadioGroup]: ../components/radio.md
[Switch]: ../components/switch.md
[Slider]: ../components/slider.md
[Calendar]: ../components/calendar.md
[RangeCalendar]: ../components/calendar.md
[DatePicker]: ../components/date_picker.md
[DateRangePicker]: ../components/date_picker.md
[DateInput]: ../components/date_input.md
[TimeInput]: ../components/time_input.md
[Table]: ../components/table.md
[Tree]: ../components/tree.md
[Text]: ../components/text.md
[Avatar]: ../components/avatar.md
[AvatarGroup]: ../components/avatar.md
[Badge]: ../components/badge.md
[Chip]: ../components/chip.md
[Icon]: ../components/icon.md
[Markdown]: ../components/markdown.md
[CodeBlock]: ../components/code_block.md
[CodeEditor]: ../components/code_editor.md
[ColorPalette]: ../components/color_palette.md
[ColorPicker]: ../components/color_picker.md
[ScreenColorPicker]: ../components/screen_color_picker.md
[Image]: ../components/image.md
[Carousel]: ../components/carousel.md
[AudioPlayer]: ../components/media_player.md
[VideoPlayer]: ../components/media_player.md
[Dialog]: ../components/dialog.md
[Drawer]: ../components/drawer.md
[Popover]: ../components/popover.md
[Tooltip]: ../components/tooltip.md
[Alert]: ../components/alert.md
[Progress]: ../components/progress.md
[CircularProgress]: ../components/progress.md
[Spinner]: ../components/spinner.md
[Skeleton]: ../components/skeleton.md
[Toast]: ../components/toast.md
[custom]: ../theme/theme-customization.md
[modes]: ../theme/theme-provider.md
[issues]: https://github.com/LingChen-tsjmdlc/HeroSideUI/issues
[contribute]: ../../CONTRIBUTING.md
[license]: ../../LICENSE
[thanks-heroui]: https://heroui.com/
[thanks-qt]: https://doc.qt.io/qtforpython-6/
[thanks-icons]: https://github.com/LingChen-tsjmdlc/pyside-iconify
