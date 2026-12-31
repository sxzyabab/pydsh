'应用帧的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素
lazy from .列宽 import 中栏下限, 侧栏上限, 侧栏收起宽, 右栏最大比, 抽屉断点

__all__=['样式模块','所有样式']

样式模块='AppFrame'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.frame{{ {样式({
    '定位':'relative','显示':'grid',
    '网格行模板':'minmax(0, 1fr) auto',
    '网格列模板':'var(--dsh-frame-sidebar-col) minmax(0, 1fr) var(--dsh-frame-rightbar-col)',
    '高度':'100%','盒模型':'border-box','溢出':'hidden',
    '背景':变量('dsw-alias-bg-base'),
})} }}

/* 列宽全由这几个变量算：偏好由 Python 写，夹紧与断点都在这里 */
{前缀}.frame{{ {样式({
    变量('dsh-frame-sidebar-col'):f'min(var(--dsh-frame-sidebar-pref, 280px), {侧栏上限}px)',
    变量('dsh-frame-rightbar-col'):(
        f'min(var(--dsh-frame-rightbar-pref, 0px), {round(右栏最大比*100)}%, '
        f'max(0px, calc(100% - var(--dsh-frame-sidebar-col) - {中栏下限}px)))'
    ),
})} }}

{前缀}.frame[data-sidebar-collapsed]{{ {样式({
    变量('dsh-frame-sidebar-col'):f'{侧栏收起宽}px',
})} }}

:global([data-windows-titlebar]) {前缀}.frame[data-sidebar-collapsed],
:global([data-platform='darwin']) {前缀}.frame[data-sidebar-collapsed]{{ {样式({
    变量('dsh-frame-sidebar-col'):'0px',
})} }}

/* 折叠姿态下侧栏贴中线；这一档不出现拖柄 */
@media (device-posture: folded) and (orientation: landscape) and (min-width: {抽屉断点}px){{
    {前缀}.frame:not([data-sidebar-drawer]):not([data-sidebar-collapsed]){{ {样式({
        变量('dsh-frame-sidebar-col'):'50%',
    })} }}
    {前缀}.frame .handle[data-side="sidebar"]{{ {样式({'显示':'none'})} }}
}}

/* 仅离散收展缓动轨道；稳态跟视口即时落地，避免橡皮筋 */
{前缀}.frame[data-animating]{{ {样式({
    '过渡':'grid-template-columns var(--ds-transition-duration-slow) var(--ds-ease-in-out)',
})} }}

{前缀}.frame[data-dragging]{{ {样式({'过渡':'none'})} }}

:global([data-windows-titlebar]) {前缀}.frame{{ {样式({
    变量('dsh-windows-content-radius'):f'16{像素}',
    '盒模型':'border-box',
    '上内边距':变量('dsh-windows-titlebar-height'),
    '背景':变量('dsw-specific-sidebar-fill'),
})} }}

:global([data-windows-titlebar]) {前缀}.centerCol{{ {样式({
    '背景':变量('dsw-alias-bg-base'),
    '边框圆角':'var(--dsh-windows-content-radius) 0 0 0',
    '角形状':'round',
})} }}

:global([data-windows-titlebar]) {前缀}.frame::before{{ {样式({
    '内容':"''",'定位':'absolute','内嵌':'0 0 auto',
    '高度':变量('dsh-windows-titlebar-height'),
    '背景':变量('dsw-specific-sidebar-fill'),
    '-webkit-app-region':'drag',
})} }}

:global([data-windows-titlebar]) {前缀}.sidebarCol{{ {样式({'右边框':'none'})} }}

@media (prefers-reduced-motion: reduce){{
    {前缀}.frame[data-animating]{{ {样式({'过渡':'none'})} }}
}}

{前缀}.sidebarCol{{ {样式({
    '网格列':1,'网格行':1,'最小宽度':0,'溢出':'hidden',
    '背景':变量('dsw-specific-sidebar-fill'),
    '右边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
})} }}

{前缀}.centerCol{{ {样式({
    '网格列':2,'网格行':1,
    '最小宽度':0,'显示':'flex','弹性方向':'column','溢出':'hidden',
})} }}

:global([data-platform='darwin']) {前缀}.frame{{ {样式({'背景':'transparent'})} }}

/* 下列 html 全局变量写在文档根，覆盖层挂到 body 也能继承；无法机械加前缀 */
:global(html[data-platform='darwin']){{
    --dsh-frame-top-clearance: 48px;
}}

:global(html[data-windows-titlebar]){{
    --dsh-frame-top-clearance: var(--dsh-windows-titlebar-height);
    --dsh-frame-chrome-top: var(--dsh-windows-titlebar-height);
}}

:global(html[data-platform='darwin']),
:global(html[data-windows-titlebar]){{
    --dsh-frame-overlay-top: calc(var(--dsh-frame-top-clearance) + 20px);
}}

:global(html[data-platform='darwin'][data-fullscreen]),
:global(html[data-windows-titlebar][data-fullscreen]){{
    --dsh-frame-overlay-top: 20px;
    --dsh-frame-chrome-top: 0px;
    --dsh-frame-top-clearance: 0px;
}}

:global([data-platform='darwin']) {前缀}.frame:not([data-sidebar-drawer]) {前缀}.sidebarCol{{ {样式({
    '右边框':'none',
})} }}

/* 全屏时的整列不透明填充。注册成颜色才能作为顶层背景参与过渡，
   不必再加一层定位覆盖或额外层叠上下文把侧栏内容压到中栏下面 */
@property --dsh-sidebar-fullscreen-fill{{
    syntax: '<color>';
    inherits: false;
    initial-value: transparent;
}}

/* 顶部一道蓝色洗色，到三分之一处消失；底部三分之一浮起一层淡蓝灰紫。
   每层都保持透明，vibrancy 才透得出来；各主题的洗色强度与底色由 ui_主题 给。
   顶层只在窗口全屏时由透明渐变为不透明的网页侧栏填充 */
:global([data-platform='darwin']) {前缀}.frame:not([data-sidebar-drawer]) {前缀}.sidebarCol{{ {样式({
    变量('dsh-sidebar-fullscreen-fill'):'transparent',
    '背景':(
        'linear-gradient(var(--dsh-sidebar-fullscreen-fill), var(--dsh-sidebar-fullscreen-fill)), '
        'linear-gradient(to bottom, var(--dsw-specific-sidebar-wash-top), '
        'var(--dsw-specific-sidebar-wash-top-clear) 35%, '
        'var(--dsw-specific-sidebar-wash-bottom-clear) 68%, '
        'var(--dsw-specific-sidebar-wash-bottom)), '
        'var(--dsw-specific-sidebar-tint)'
    ),
    '过渡':'--dsh-sidebar-fullscreen-fill var(--ds-transition-duration) var(--ds-ease-in-out)',
})} }}

:global([data-platform='darwin'][data-fullscreen]) {前缀}.frame:not([data-sidebar-drawer]) {前缀}.sidebarCol{{ {样式({
    变量('dsh-sidebar-fullscreen-fill'):变量('dsw-specific-sidebar-fill'),
})} }}

@media (prefers-reduced-motion: reduce){{
    :global([data-platform='darwin']) {前缀}.frame:not([data-sidebar-drawer]) {前缀}.sidebarCol{{ {样式({
        '过渡':'none',
    })} }}
}}

/* macOS 降低透明度：系统把窗口 vibrancy 压成纯灰，薄底色与洗色在它上面会发白。
   换成同一令牌 90% 不透明的填充，深浅两套一致 */
@media (prefers-reduced-transparency: reduce){{
    :global([data-platform='darwin']) {前缀}.frame:not([data-sidebar-drawer]) {前缀}.sidebarCol{{ {样式({
        '背景':(
            'linear-gradient(var(--dsh-sidebar-fullscreen-fill), var(--dsh-sidebar-fullscreen-fill)), '
            'color-mix(in srgb, var(--dsw-specific-sidebar-fill) 90%, transparent)'
        ),
    })} }}
}}

:global([data-platform='darwin']) {前缀}.centerCol{{ {样式({
    '背景':变量('dsw-alias-bg-base'),
    '左边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
})} }}

:global([data-platform='darwin']) {前缀}.rightbarCol{{ {样式({
    '背景':变量('dsw-alias-bg-base'),
})} }}

:global([data-platform='darwin']) [data-sidebar-collapsed] {前缀}.centerCol{{ {样式({
    '左边框':'none',
})} }}

:global([data-platform='darwin']) {前缀}.frame[data-sidebar-collapsed]{{ {样式({
    变量('dsh-frame-leading-clearance'):f'160{像素}',
})} }}

:global([data-platform='darwin'][data-fullscreen]) {前缀}.frame[data-sidebar-collapsed]{{ {样式({
    变量('dsh-frame-leading-clearance'):f'84{像素}',
})} }}

:global([data-platform='darwin'][data-fullscreen]) {前缀}.leadingSeat{{ {样式({
    '左':f'12{像素}',
})} }}

{前缀}.leadingSeat{{ {样式({
    '定位':'absolute','上':f'11{像素}','左':f'88{像素}','层叠顺序':15,
    '显示':'flex','交叉轴对齐':'center',
    '-webkit-app-region':'no-drag',
})} }}

{前缀}.handle{{ {样式({
    '定位':'absolute','网格区域':'1 / 1 / 2 / -1',
    '上':0,'下':0,'宽度':f'8{像素}',
    '光标':'col-resize','层叠顺序':11,'触摸动作':'none',
})} }}

/* 横坐标跟列宽变量走，Python 不写位置 */
{前缀}.handle[data-side="sidebar"]{{ {样式({
    '左':变量('dsh-frame-sidebar-col'),'左外边距':f'-4{像素}',
})} }}
{前缀}.handle[data-side="rightbar"]{{ {样式({
    '右':变量('dsh-frame-rightbar-col'),'右外边距':f'-4{像素}',
})} }}

{前缀}.frame[data-animating] .handle{{ {样式({
    '过渡':'left var(--ds-transition-duration-slow) var(--ds-ease-in-out)',
})} }}

{前缀}.frame[data-dragging] .handle{{ {样式({'过渡':'none'})} }}

{前缀}.frame[data-rightbar-fullscreen],
{前缀}.frame[data-rightbar-fullscreen] .handle,
{前缀}.frame[data-rightbar-instant],
{前缀}.frame[data-rightbar-instant] .handle{{ {样式({'过渡':'none'})} }}

@media (prefers-reduced-motion: reduce){{
    {前缀}.frame[data-animating] .handle{{ {样式({'过渡':'none'})} }}
}}

{前缀}.rightbarCol{{ {样式({
    '网格列':3,'网格行':1,
    '定位':'relative','最小宽度':0,'溢出':'visible',
})} }}

{前缀}.mainPanel{{ {样式({
    '显示':'flex','弹性方向':'column','弹性':1,
    '最小宽度':0,'最小高度':0,
})} }}

{前缀}.frame[data-sidebar-drawer]{{ {样式({
    变量('dsh-frame-sidebar-col'):'0px',
    变量('dsh-frame-leading-clearance'):f'84{像素}',
    '溢出':'clip',
})} }}

:global(html:not([data-platform])) {前缀}.frame[data-sidebar-drawer]{{ {样式({
    变量('dsh-frame-leading-clearance'):f'48{像素}',
})} }}

{前缀}.frame[data-sidebar-drawer] .mainPanel[data-global-panel]{{ {样式({
    '上内边距':'max(0px, calc(48px - var(--dsh-frame-top-clearance, 0px)))',
})} }}

{前缀}.frame[data-sidebar-drawer] .sidebarCol{{ {样式({
    '定位':'absolute','网格区域':'auto','内嵌':'0 auto 0 0',
    '宽度':'min(var(--dsh-frame-sidebar-pref, 280px), calc(100vw - 48px))',
    '层叠顺序':71,'盒模型':'border-box','右边框':'none',
    '变换':'none','可见性':'visible',
    '过渡':'transform var(--ds-transition-duration-slow) var(--ds-ease-in-out)',
})} }}

{前缀}.frame[data-sidebar-drawer][data-sidebar-collapsed] .sidebarCol{{ {样式({
    '变换':'translateX(-100%)','可见性':'hidden',
    '过渡':'transform var(--ds-transition-duration-slow) var(--ds-ease-in-out), visibility 0s linear var(--ds-transition-duration-slow)',
})} }}

{前缀}.frame[data-sidebar-drawer][data-sidebar-instant] .sidebarCol{{ {样式({
    '过渡':'none',
})} }}

{前缀}.drawerMask{{ {样式({
    '定位':'absolute','内嵌':'var(--dsh-frame-chrome-top, 0px) 0 0',
    '层叠顺序':70,'背景':变量('dsw-alias-bg-mask-1'),
    '背景滤镜':变量('dsw-mask-blur'),'不透明度':0,
    '指针事件':'none',
    '过渡':'opacity var(--ds-transition-duration-slow) var(--ds-ease-in-out)',
})} }}

{前缀}.frame[data-sidebar-drawer]:not([data-sidebar-collapsed]) .drawerMask{{ {样式({
    '不透明度':1,'指针事件':'auto',
})} }}

{前缀}.frame[data-sidebar-drawer] .leadingSeat{{ {样式({
    '上':f'11{像素}','左':f'12{像素}',
})} }}

:global([data-platform='darwin']) {前缀}.frame[data-sidebar-drawer]{{ {样式({
    变量('dsh-frame-leading-clearance'):f'160{像素}',
})} }}

:global([data-platform='darwin']) {前缀}.frame[data-sidebar-drawer] .leadingSeat{{ {样式({
    '左':f'88{像素}',
})} }}

:global([data-platform='darwin'][data-fullscreen]) {前缀}.frame[data-sidebar-drawer]{{ {样式({
    变量('dsh-frame-leading-clearance'):f'84{像素}',
})} }}

:global([data-platform='darwin'][data-fullscreen]) {前缀}.frame[data-sidebar-drawer] .leadingSeat{{ {样式({
    '左':f'12{像素}',
})} }}

@media (prefers-reduced-motion: reduce){{
    {前缀}.frame[data-sidebar-drawer] .sidebarCol,
    {前缀}.frame[data-sidebar-drawer][data-sidebar-collapsed] .sidebarCol,
    {前缀}.drawerMask{{ {样式({'过渡':'none'})} }}
}}

{前缀}.bottomRow{{ {样式({
    '网格列':'1 / -1','最小宽度':0,'最小高度':0,
    '溢出':'auto','背景':变量('dsw-alias-bg-base'),
})} }}

{前缀}.overlayLayer{{ {样式({
    '定位':'absolute','内嵌':0,'层叠顺序':20,'指针事件':'none',
})} }}

{前缀}.overlayLayer > *{{ {样式({'指针事件':'auto'})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'应用帧样式',
}]
