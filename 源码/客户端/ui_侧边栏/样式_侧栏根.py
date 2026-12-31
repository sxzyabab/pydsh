'侧栏根的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒,字号倍,容器宽

__all__=['样式模块','所有样式']

样式模块='sidebar'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
/* Sidebar column (figma 133:7629): vertical stack, padding 12/6, sidebar
   fill + 1px right border painted by the layout column. Collapse is a
   slide + crossfade, not a morph: the content holds its frozen expanded
   layout (inline width set by the component) and fades in place (.fading)
   while the sliding column (AppFrame grid tracks) clips it; the rail layout
   (.collapsed) only applies after the fade settles, so nothing reflows
   mid-slide. */
/* The sidebar is elevated above the conversation surface, so a revealed
   scrollbar uses the l2 pair. .quietBars hides it without changing layout. */
{前缀}.root{{ {样式({
    变量('dsh-sidebar-inline-padding'):f'12{像素}',
    '显示':'flex',
    '弹性方向':'column',
    '高度':'100%',
    '内边距':f'6{像素} var(--dsh-sidebar-inline-padding)',
    '盒模型':'border-box',
    '背景':变量('dsw-specific-sidebar-fill'),
    '颜色':变量('dsw-alias-label-primary'),
    '字号':f'14{像素}',
    变量('dsh-scrollbar-thumb'):变量('dsw-alias-scrollbar-bg-l2'),
    变量('dsh-scrollbar-thumb-hover'):变量('dsw-alias-scrollbar-hover-l2'),
})} }}

/* macOS desktop: the AppFrame column owns the translucent sidebar tint; an
   opaque fill here would sit on top of it and block the window vibrancy. */
:global([data-platform='darwin']) {前缀}.root{{ {样式({
    '背景':'transparent',
})} }}

/* Rail geometry (figma rail spec): 36x36 control boxes centered in the 56px
   rail (10px side padding), 12px vertical rhythm, 18px from the rail top to
   the whale's box (24px to the 24-wide whale glyph itself). */
{前缀}.root.collapsed{{ {样式({
    '内边距':f'18{像素} 10{像素} 6{像素}',
})} }}

/* The brand stays in the sidebar; fixed caption controls survive zero-width collapse. */
:global([data-windows-titlebar]) {前缀}.root .logoRow{{ {样式({
    '高度':f'40{像素}',
    '外边距':0,
    '内边距':0,
})} }}

:global([data-windows-titlebar]) {前缀}.toggle{{ {样式({
    '定位':'fixed',
    '上':f'calc((var(--dsh-windows-titlebar-height) - 28{像素}) / 2)',
    '左':f'12{像素}',
    '层叠顺序':30,
    '-webkit-app-region':'no-drag',
})} }}

:global([data-windows-titlebar]) {前缀}.root.collapsed .logoRow{{ {样式({
    '高度':0,
})} }}

:global([data-windows-titlebar]) {前缀}.root:not(.collapsed) .brand{{ {样式({
    '左内边距':f'4{像素}',
})} }}

:global([data-windows-titlebar]) {前缀}.brandIdentity{{ {样式({
    '变换':f'translateY(1{像素})',
})} }}

:global([data-windows-titlebar]) {前缀}.brandMark{{ {样式({
    '变换':f'translateX(1{像素})',
})} }}

:global([data-windows-titlebar]) {前缀}.brandName{{ {样式({
    '字重':400,
})} }}

:global([data-windows-titlebar]) {前缀}.root.collapsed{{ {样式({
    '内边距':0,
})} }}

:global([data-windows-titlebar]) {前缀}.root:not(.collapsed) .newSession{{ {样式({
    '上外边距':f'8{像素}',
    '左外边距':0,
})} }}

:global([data-windows-titlebar]) {前缀}.collapsed .panelList,
:global([data-windows-titlebar]) {前缀}.collapsed .regionArea,
:global([data-windows-titlebar]) {前缀}.collapsed .footArea{{ {样式({
    '显示':'none',
})} }}

:global(html[data-windows-titlebar]:has([data-sidebar-collapsed='true'])){{ {样式({
    变量('dsh-windows-menu-start'):f'84{像素}',
})} }}

:global([data-windows-titlebar]) {前缀}.collapsed .newSession{{ {样式({
    '定位':'fixed',
    '上':f'calc((var(--dsh-windows-titlebar-height) - 28{像素}) / 2)',
    '左':f'48{像素}',
    '外边距':0,
    '内边距':0,
    '边框':'none',
    '层叠顺序':30,
    '-webkit-app-region':'no-drag',
})} }}

:global([data-windows-titlebar]) {前缀}.railIn .iconButton,
:global([data-windows-titlebar]) {前缀}.railIn .newSession{{ {样式({
    '动画':'none',
})} }}

:global([data-windows-titlebar]) {前缀}.collapsed .toggle,
:global([data-windows-titlebar]) {前缀}.collapsed .newSession{{ {样式({
    '宽度':f'28{像素}',
    '高度':f'28{像素}',
    '边框圆角':变量('dsw-radius-sm'),
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

:global([data-windows-titlebar]) {前缀}.collapsed .toggle .panelIcon{{ {样式({
    '显示':'inline',
})} }}

/* Scrollbars in the column are a pointer affordance, so the page owns them:
   no Python callback, no round trip. Hidden by default, shown while the
   pointer is over the column. `transparent` rather than `display: none`
   keeps the reservation (`scrollbar-gutter: stable`), so revealing the thumb
   never reflows a row. */
{前缀}.root{{ {样式({
    变量('dsh-scrollbar-thumb'):'transparent',
    变量('dsh-scrollbar-thumb-hover'):'transparent',
})} }}

{前缀}.root:hover{{ {样式({
    变量('dsh-scrollbar-thumb'):变量('dsw-alias-scrollbar-bg-l2'),
    变量('dsh-scrollbar-thumb-hover'):变量('dsw-alias-scrollbar-hover-l2'),
})} }}

/* Collapse phase 1: the whole frozen-width content fades out in place over
   150ms; at settle the children unmount/snap to the rail layout. */
{前缀}.fading > *{{ {样式({
    '不透明度':0,
    '过渡':f'opacity 150{毫秒} var(--ds-ease-in-out)',
})} }}

/* Wide-only content fades back in on expand remount. */
{前缀}.wide{{ {样式({
    '动画':f'sidebar-wide-in 200{毫秒} var(--ds-ease-in-out)',
})} }}

@keyframes sidebar-wide-in{{
    from{{ {样式({
        '不透明度':0,
    })} }}
}}

/* At the 150ms rail settle, the upper controls enter from the former
   rail right edge over the remaining 150ms of the AppFrame track transition.
   The bottom-pinned settings seat shares their opacity timeline but stays
   horizontally fixed. Only a live collapse gets .railIn; a cold collapsed
   render stays static. */
{前缀}.railIn .iconButton,
{前缀}.railIn .newSession,
{前缀}.railIn .panelList,
{前缀}.railIn .regionArea{{ {样式({
    '动画':f'sidebar-rail-in 150{毫秒} var(--ds-ease-in-out) backwards',
})} }}

{前缀}.railIn .footArea{{ {样式({
    '动画':f'sidebar-rail-fade-in 150{毫秒} var(--ds-ease-in-out) backwards',
})} }}

@keyframes sidebar-rail-in{{
    from{{ {样式({
        '不透明度':0,
        '变换':f'translateX(49{像素})',
    })} }}
}}

@keyframes sidebar-rail-fade-in{{
    from{{ {样式({
        '不透明度':0,
    })} }}
}}

/* macOS hiddenInset titlebar: the strip spans the column's top edge (negative
   margins cancel the root padding) so it clears the traffic lights at
   (16, 18). The strip marks itself `data-window-drag` in markup (SidebarRoot), so
   its own run is the column's draggable geometry and no frame band has to match
   the strip's height; the toggle inside subtracts via the base.css rule. */
/* The 2px foot centres the 28px toggle at y 25, level with the collapsed
   seat (ui-layout .leadingSeat, top 11) and the conversation title row, so
   collapse/expand never shifts it vertically. */
{前缀}.topStrip{{ {样式({
    '弹性':'none',
    '显示':'flex',
    '交叉轴对齐':'center',
    '主轴对齐':'flex-end',
    '高度':f'52{像素}',
    '盒模型':'border-box',
    '外边距':f'-6{像素} calc(-1 * var(--dsh-sidebar-inline-padding)) 0',
    '内边距':f'0 12{像素} 2{像素}',
})} }}

/* Window fullscreen hides the traffic lights (html[data-fullscreen], desktop
   preload): the toggle takes their spot at the strip's left edge. */
:global([data-fullscreen]) {前缀}.topStrip{{ {样式({
    '主轴对齐':'flex-start',
})} }}

/* The strip's full 52px foot leaves the wordmark too low; the content column
   tucks 12px back under it, still clear of the toggle (28px control centered
   in the strip ends at y 40). */
{前缀}.topStrip + .logoRow{{ {样式({
    '上外边距':f'-12{像素}',
})} }}

/* Logo row (figma pad (4,8,4,8)): expanded keeps the panel toggle at the
   right edge; the rail gives every control the same base left anchor before
   the shared entry translation is applied. macOS hiddenInset titlebar: the row
   is marked `data-window-drag` in markup (SidebarRoot), so ui-web base.css's
   single darwin rule carries the drag over its own box — below the top strip
   (40–100px: the strip's 52px foot with the row's -12px tuck). The brand rides
   that box (SidebarRoot renders the wordmark as a plain span there, so the
   global interactive no-drag rule never subtracts it); the dedicated New
   Session button below keeps the pointer and keyboard paths. Safe as a drag
   source: it precedes the sidebar's overlay slots in document order, so their
   no-drag still wins. */
{前缀}.logoRow{{ {样式({
    '弹性':'none',
    '显示':'flex',
    '交叉轴对齐':'center',
    '主轴对齐':'flex-end',
    '间距':f'8{像素}',
    '高度':f'60{像素}',
    '内边距':f'8{像素} 0 8{像素} 4{像素}',
    '下外边距':f'4{像素}',
    '盒模型':'border-box',
    '溢出':'hidden',
})} }}

/* The settled rail's 36px toggle is wider than this 35px row; the base row's clip would cut
   the control's right edge, so the rail stops clipping once the slide has settled. */
{前缀}.collapsed .logoRow{{ {样式({
    '高度':f'36{像素}',
    '内边距':0,
    '下外边距':f'12{像素}',
    '主轴对齐':'flex-start',
    '溢出':'visible',
})} }}

/* Brand group (figma I133:7632): the full wordmark rides the text ink
   (figma flows: the main-screen instance is black; blue is brand
   emphasis only). A button only in behavior (New Session shortcut): the
   pointer cursor is the sole affordance — no hover chrome on the mark. */
{前缀}.brand{{ {样式({
    '弹性':1,
    '最小宽度':0,
    '显示':'inline-flex',
    '交叉轴对齐':'center',
    '溢出':'hidden',
    '内边距':0,
    '边框':'none',
    '背景':'transparent',
    '颜色':'inherit',
    '光标':'pointer',
})} }}

/* On macOS the brand is a window-drag surface, not a New Session button;
   a pointer cursor would promise a click that drags the window instead. */
:global([data-platform='darwin']) {前缀}.brand{{ {样式({
    '光标':'default',
})} }}

/* Mark and name are independent slots; the shell owns their shared baseline,
   spacing, and height so either occupant can vary in width. */
{前缀}.brandIdentity{{ {样式({
    '显示':'inline-flex',
    '交叉轴对齐':'center',
    '间距':f'8{像素}',
    '高度':f'24{像素}',
    '最小宽度':0,
})} }}

{前缀}.brandMark{{ {样式({
    '弹性':'none',
    '显示':'inline-flex',
    '交叉轴对齐':'center',
    '主轴对齐':'center',
})} }}

{前缀}.brandName{{ {样式({
    '显示':'inline-flex',
    '交叉轴对齐':'center',
    '间距':f'6{像素}',
    '最小宽度':0,
    '高度':f'24{像素}',
    '字号':f'18{像素}',
    '字重':600,
    '行高':f'24{像素}',
    '字间距':f'0.04{字号倍}',
})} }}

{前缀}.fallbackBrandName{{ {样式({
    '字号':f'17{像素}',
    '字间距':f'0{像素}',
    '空白':'nowrap',
})} }}

{前缀}.localBuildBrand{{ {样式({
    '弹性':'none',
    '显示':'inline-flex',
    '弹性方向':'column',
    '交叉轴对齐':'flex-start',
    '主轴对齐':'center',
    '间距':f'1{像素}',
    '高度':f'24{像素}',
    '空白':'nowrap',
})} }}

{前缀}.localBuildTitle{{ {样式({
    '字号':f'12{像素}',
    '行高':f'13{像素}',
    '字间距':0,
})} }}

{前缀}.iconButton{{ {样式({
    '定位':'relative',
    '弹性':'none',
    '显示':'inline-flex',
    '交叉轴对齐':'center',
    '主轴对齐':'center',
    '宽度':f'28{像素}',
    '高度':f'28{像素}',
    '边框':'none',
    '边框圆角':变量('dsw-radius-sm'),
    '内边距':0,
    '背景':'transparent',
    '光标':'pointer',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.iconButton:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

/* The toggle is flush with .logoRow, which clips its own overflow, so an outward ring loses
   the pixels that leave the row. Draw this control's ring inside its own box instead. */
{前缀}.iconButton.toggle:focus-visible{{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'-2{像素}',
})} }}

/* Rail hovers share the panel rows' and New Session's 12px rounding. */
{前缀}.collapsed .iconButton{{ {样式({
    '宽度':f'36{像素}',
    '高度':f'36{像素}',
    '边框圆角':变量('dsw-radius-md'),
})} }}

/* Rail logo swap: collapsed, the toggle rests as the whale mark (brand ink,
   no hover circle) and hovering reveals the panel icon — the expand
   affordance (figma sidebar-hover flow). Expanded it is a plain panel icon. */
{前缀}.collapsed .toggle .panelIcon{{ {样式({
    '显示':'none',
})} }}

{前缀}.collapsed .toggle:hover .panelIcon{{ {样式({
    '显示':'inline',
})} }}

{前缀}.collapsed .toggle:hover .railMark{{ {样式({
    '显示':'none',
})} }}

{前缀}.railMark{{ {样式({
    '显示':'inline-flex',
    '交叉轴对齐':'center',
    '主轴对齐':'center',
})} }}

/* Rail icons ride the primary ink (figma rail spec); expanded keeps the
   secondary icon-button ink. */
{前缀}.collapsed .iconButton{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.buildVersion{{ {样式({
    '弹性':'none',
    '显示':'inline-flex',
    '交叉轴对齐':'center',
    '高度':f'10{像素}',
    '内边距':f'0 3{像素}',
    '边框圆角':f'2{像素}',
    '颜色':变量('dsw-alias-label-primary-inverted'),
    '背景':变量('dsw-alias-label-primary'),
    '字体族':变量('ds-font-family-code'),
    '字号':f'6{像素}',
    '字重':500,
    '行高':f'10{像素}',
    '空白':'nowrap',
})} }}

/* New Session: 38px bar, 12px radius (figma 133:7634 geometry, squared-off
   corners); collapsed it renders as the rail's plain icon control. */
{前缀}.newSession{{ {样式({
    '容器类型':'inline-size',
    '定位':'relative',
    '弹性':'none',
    '显示':'flex',
    '交叉轴对齐':'center',
    '主轴对齐':'center',
    '间距':0,
    '高度':f'38{像素}',
    '内边距':f'8{像素} 12{像素}',
    '外边距':f'0 2{像素} 12{像素}',
    '盒模型':'border-box',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
    '边框圆角':变量('dsw-radius-md'),
    '背景':变量('dsw-alias-button-elevated-fill'),
    '颜色':变量('dsw-alias-label-primary'),
    '字号':f'14{像素}',
    '字重':500,
    '行高':f'22{像素}',
    '光标':'pointer',
    '溢出':'hidden',
})} }}

{前缀}.newSession:hover{{ {样式({
    '背景':变量('dsw-alias-button-floating-hover'),
})} }}

/* macOS: the themed elevated fill reads as a foreign slab on the vibrancy
   sidebar; a white wash sits in the glass like native macOS sidebar
   controls. Dark keeps the same white ink at lower alpha. */
:global([data-platform='darwin']) {前缀}.newSession{{ {样式({
    '背景':'rgb(255 255 255 / 0.55)',
})} }}

:global([data-platform='darwin']) {前缀}.newSession:hover{{ {样式({
    '背景':'rgb(255 255 255 / 0.3)',
})} }}

:global([data-platform='darwin']) :global([data-ds-dark-theme]) {前缀}.newSession{{ {样式({
    '背景':'rgb(255 255 255 / 0.15)',
})} }}

:global([data-platform='darwin']) :global([data-ds-dark-theme]) {前缀}.newSession:hover{{ {样式({
    '背景':'rgb(255 255 255 / 0.2)',
})} }}

{前缀}.collapsed .newSession{{ {样式({
    '自身交叉轴对齐':'flex-start',
    '宽度':f'36{像素}',
    '高度':f'36{像素}',
    '内边距':0,
    '外边距':f'0 0 12{像素}',
    '间距':0,
    '边框颜色':'transparent',
    '背景':'transparent',
})} }}

{前缀}.collapsed .newSession:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.newSessionLabel{{ {样式({
    '最大宽度':f'200{像素}',
    '溢出':'hidden',
    '空白':'nowrap',
})} }}

{前缀}.collapsed .newSessionLabel{{ {样式({
    '最大宽度':0,
})} }}

{前缀}.newSessionLabelMask{{ {样式({
    '弹性':1,
    '最小宽度':0,
})} }}

{前缀}.newSession:is(:hover,:focus-visible) .newSessionLabelMask:has(+ .newSessionShortcut){{ {样式({
    '溢出':'hidden',
    '遮罩图像':f'linear-gradient(to right, black calc(100% - 16{像素}), transparent)',
})} }}

{前缀}.newSessionContent{{ {样式({
    '显示':'flex',
    '宽度':f'100{容器宽}',
    '交叉轴对齐':'center',
    '主轴对齐':'center',
    '间距':f'6{像素}',
})} }}

{前缀}.newSessionContent > svg{{ {样式({
    '弹性':'none',
})} }}

{前缀}.newSessionShortcut{{ {样式({
    '不透明度':0,
    '显示':'inline-flex',
    '弹性':'none',
    '指针事件':'none',
    '字重':400,
})} }}

{前缀}.newSession:is(:hover,:focus-visible) .newSessionShortcut{{ {样式({
    '不透明度':1,
})} }}

{前缀}.panelList{{ {样式({
    '弹性':'none',
    '显示':'flex',
    '弹性方向':'column',
    '间距':f'4{像素}',
    '下外边距':f'8{像素}',
})} }}

/* Panel entries share the New Session bar's 12px radius and 2px inset, the
   session rows' hover/selected surface, and the primary ink. */
{前缀}.panelRow{{ {样式({
    '显示':'flex',
    '交叉轴对齐':'center',
    '间距':f'8{像素}',
    '外边距':f'0 2{像素}',
    '最小高度':f'36{像素}',
    '内边距':f'7{像素} 8{像素}',
    '盒模型':'border-box',
    '边框':'none',
    '边框圆角':变量('dsw-radius-md'),
    '背景':'transparent',
    '颜色':变量('dsw-alias-label-primary'),
    '字体':'inherit',
    '行高':f'22{像素}',
    '文本对齐':'left',
    '光标':'pointer',
})} }}

{前缀}.panelRow:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.panelRow.panelActive{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.panelRow:focus-visible{{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'-2{像素}',
})} }}

{前缀}.panelGlyph{{ {样式({
    '弹性':'none',
    '显示':'inline-flex',
    '交叉轴对齐':'center',
    '主轴对齐':'center',
})} }}

{前缀}.panelTitle{{ {样式({
    '最小宽度':0,
    '溢出':'hidden',
    '文本溢出':'ellipsis',
    '空白':'nowrap',
})} }}

{前缀}.collapsed .panelList{{ {样式({
    '间距':f'12{像素}',
    '下外边距':f'12{像素}',
})} }}

{前缀}.collapsed .panelRow{{ {样式({
    '宽度':f'36{像素}',
    '高度':f'36{像素}',
    '主轴对齐':'center',
    '外边距':0,
    '内边距':0,
    '颜色':变量('dsw-alias-label-primary'),
})} }}

/* Region seat: always mounted so the foot never moves. Its trailing margin
   cancels the wide shell inset so the nested scrollbar can sit at the sidebar
   edge; the browser restores that inset inside its own rows. */
{前缀}.regionArea{{ {样式({
    '弹性':1,
    '最小高度':0,
    '显示':'flex',
    '弹性方向':'column',
    '左外边距':f'-4{像素}',
    '右外边距':'calc(-1 * var(--dsh-sidebar-inline-padding))',
    '左内边距':f'4{像素}',
    '溢出':'hidden',
})} }}

{前缀}.collapsed .regionArea{{ {样式({
    '左外边距':0,
    '右外边距':0,
    '左内边距':0,
})} }}

/* Footer seats: additive actions stack above Settings. Each occupant owns its
   button geometry and hover chrome. */
{前缀}.footArea{{ {样式({
    '弹性':'none',
    '显示':'flex',
    '弹性方向':'column',
})} }}

{前缀}.settingsArea,
{前缀}.footerActions{{ {样式({
    '弹性':'none',
    '最小宽度':0,
    '宽度':'100%',
})} }}

{前缀}.footerActions{{ {样式({
    '显示':'flex',
})} }}

{前缀}.collapsed .footArea{{ {样式({
    '交叉轴对齐':'center',
})} }}

{前缀}.collapsed .settingsArea,
{前缀}.collapsed .footerActions{{ {样式({
    '显示':'flex',
    '主轴对齐':'center',
    '宽度':'auto',
})} }}

@media (prefers-reduced-motion: reduce){{
    {前缀}.wide,
    {前缀}.fading > *,
    {前缀}.railIn .iconButton,
    {前缀}.railIn .newSession,
    {前缀}.railIn .panelList,
    {前缀}.railIn .footArea,
    {前缀}.railIn .regionArea{{ {样式({
        '过渡':'none',
        '动画':'none',
    })} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'侧栏根样式',
}]
