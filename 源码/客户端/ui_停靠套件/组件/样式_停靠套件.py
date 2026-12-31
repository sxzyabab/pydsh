'停靠套件整表样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒,视口宽

__all__=['样式模块','所有样式']

样式模块='dockkit'
前缀=f'[data-dsh-css="{样式模块}"]'
提示入场=f'{样式模块}-dockHintIn'
行渐变=(
    'linear-gradient(to bottom, transparent, var(--dsw-alias-label-caption) 50%, transparent) '
    'center / 1px 100% no-repeat'
)
列渐变=(
    'linear-gradient(to right, transparent, var(--dsw-alias-label-caption) 50%, transparent) '
    'center / 100% 1px no-repeat'
)
悬浮阴影=(
    '0 0 0 0.5px var(--dsw-alias-border-l2), '
    '0 6px 18px rgba(0,0,0,0.18)'
)

样式文本=f'''
{前缀}.split{{ {样式({
    '显示':'flex','弹性':'1 1 auto','最小宽度':0,'最小高度':0,
})} }}

{前缀}.splitRow{{ {样式({'弹性方向':'row'})} }}

{前缀}.splitColumn{{ {样式({'弹性方向':'column'})} }}

{前缀}.splitCell{{ {样式({
    '显示':'flex','弹性基准':0,'最小宽度':0,'最小高度':0,
})} }}

{前缀}.divider{{ {样式({
    '定位':'relative','层叠顺序':1,'弹性':'none','触摸动作':'none',
})} }}

{前缀}.divider::before,{前缀}.divider::after{{ {样式({
    '内容':"''",'定位':'absolute',
})} }}

{前缀}.divider::before{{ {样式({
    '背景':变量('dsw-alias-border-l4'),
})} }}

{前缀}.splitRow > .divider{{ {样式({
    '宽度':0,'光标':'col-resize',
})} }}

{前缀}.splitRow > .divider::before{{ {样式({
    '上':0,'下':0,'左':f'-0.25{像素}','宽度':f'0.5{像素}',
})} }}

{前缀}.splitRow > .divider::after{{ {样式({
    '上':0,'下':0,'左':f'-4{像素}','右':f'-4{像素}',
})} }}

{前缀}.splitColumn > .divider{{ {样式({
    '高度':0,'光标':'row-resize',
})} }}

{前缀}.splitColumn > .divider::before{{ {样式({
    '左':0,'右':0,'上':f'-0.25{像素}','高度':f'0.5{像素}',
})} }}

{前缀}.splitColumn > .divider::after{{ {样式({
    '左':0,'右':0,'上':f'-4{像素}','下':f'-4{像素}',
})} }}

{前缀}.divider::after{{ {样式({
    '不透明度':0,'过渡':f'opacity {120*毫秒} ease-out',
})} }}

{前缀}.divider:hover::after{{ {样式({'不透明度':1})} }}

{前缀}.splitRow > .divider::after{{ {样式({'背景':行渐变})} }}

{前缀}.splitColumn > .divider::after{{ {样式({'背景':列渐变})} }}

{前缀}.surface{{ {样式({
    '显示':'flex','弹性':'1 1 auto','最小宽度':0,'最小高度':0,
    '定位':'relative',
})} }}

{前缀}.tabLayout{{ {样式({
    '显示':'grid','弹性':'1 1 auto',
    '网格行模板':'minmax(0, 1fr)',
    '最小宽度':0,'最小高度':0,
})} }}

{前缀}.tabHost{{ {样式({
    '最小宽度':0,'最小高度':0,'指针事件':'auto','背景':变量('dsw-alias-bg-base'),
})} }}

{前缀}.tabHostBody{{ {样式({
    '定位':'relative','最小宽度':0,
})} }}

{前缀}.pane{{ {样式({
    '显示':'flex','弹性':'1 1 auto','弹性方向':'column',
    '最小宽度':0,'最小高度':0,'溢出':'hidden',
})} }}

{前缀}.pane:focus,{前缀}.float:focus{{ {样式({'轮廓':'none'})} }}

{前缀}.paneBody{{ {样式({
    '定位':'relative','弹性':'1 1 auto','最小宽度':0,'最小高度':0,
    '溢出':'auto',
    变量('dsh-scrollbar-thumb'):'var(--dsw-alias-scrollbar-bg-l2)',
    变量('dsh-scrollbar-thumb-hover'):'var(--dsw-alias-scrollbar-hover-l2)',
})} }}

{前缀}.empty{{ {样式({
    '外边距':0,'内边距':f'12{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':'var(--dsh-content-font-size-secondary, 13px)',
})} }}

{前缀}.tabStrip{{ {样式({
    '显示':'flex','弹性':'none','间距':f'4{像素}','交叉轴对齐':'center',
    '高度':f'28{像素}',
    '内边距':'10px 6px 0 var(--dsh-dockkit-strip-inline-start, 10px)',
    '触摸动作':'none',
})} }}

{前缀}.stripTabs{{ {样式({
    '显示':'flex','弹性':'0 1 auto','交叉轴对齐':'center',
    '最小宽度':0,'水平溢出':'auto','垂直溢出':'hidden',
    '滚动条宽度':'none','触摸动作':'none',
})} }}

{前缀}.stripTabs::-webkit-scrollbar{{ {样式({'显示':'none'})} }}

{前缀}.stripFill{{ {样式({
    '弹性':'1 1 0','最小宽度':0,
})} }}

{前缀}.stripChrome{{ {样式({
    '显示':'flex','弹性':'none','间距':f'8{像素}','交叉轴对齐':'center',
    '高度':f'28{像素}','左外边距':f'4{像素}',
})} }}

:global(html[data-platform='darwin']) {前缀}.stripTabs,
:global(html[data-platform='darwin']) {前缀}.stripChrome,
:global(html[data-platform='darwin']) {前缀}.paneBody,
:global(html[data-platform='darwin']) {前缀}.float,
:global(html[data-platform='darwin']) {前缀}.divider{{ {样式({
    '-webkit-app-region':'no-drag',
})} }}

{前缀}.slot{{ {样式({
    '显示':'flex','弹性':'none','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'10{像素}','高度':f'28{像素}',
})} }}

{前缀}.slot::before{{ {样式({
    '内容':"''",'宽度':f'0.5{像素}','高度':f'14{像素}',
    '背景':变量('dsw-alias-border-l4'),
})} }}

{前缀}.slotCaret{{ {样式({
    '定位':'fixed','层叠顺序':11,
    '宽度':f'2{像素}','高度':f'20{像素}',
    '背景':变量('dsw-alias-brand-primary-new-colorprimary-new-color'),
})} }}

{前缀}.tab{{ {样式({
    '定位':'relative','显示':'flex','弹性':'0 1 auto','交叉轴对齐':'center',
    '最小宽度':f'80{像素}','最大宽度':f'170{像素}','高度':f'28{像素}',
    '内边距':f'0 10{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
    '字号':'var(--dsh-content-font-size-secondary, 13px)',
    '行高':1,'空白':'nowrap',
    '边框圆角':变量('dsw-radius-sm'),
    '光标':'pointer','触摸动作':'none','用户选择':'none',
})} }}

{前缀}.tabTitle{{ {样式({
    '显示':'flex','弹性':'1 1 auto','间距':f'5{像素}','交叉轴对齐':'center',
    '最小宽度':0,'溢出':'hidden','行高':1.4,
})} }}

{前缀}.tab:not(.floatTitle):hover .tabTitle,
{前缀}.tab:not(.floatTitle):focus-within .tabTitle,
{前缀}.tabActive .tabTitle{{ {样式({
    '遮罩图像':'linear-gradient(to right, black calc(100% - 30px), transparent calc(100% - 14px))',
})} }}

{前缀}.tabClose{{ {样式({
    '定位':'absolute','上':f'4{像素}','右':f'4{像素}',
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'20{像素}','高度':f'20{像素}','内边距':0,
    '颜色':变量('dsw-alias-label-tertiary'),'行高':1,
    '背景':'transparent','边框':'none',
    '边框圆角':变量('dsw-radius-sm'),
    '光标':'pointer','不透明度':0,'指针事件':'none',
})} }}

{前缀}.tab:hover .tabClose,
{前缀}.tab:focus-within .tabClose,
{前缀}.tabActive .tabClose{{ {样式({
    '不透明度':1,'指针事件':'auto',
})} }}

{前缀}.tabClose:hover{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.tab:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.tabActive{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
    '背景':变量('dsw-alias-markdown-tag'),
})} }}

{前缀}.tab.tabQuiet,{前缀}.tab.tabQuiet:hover{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
    '背景':'transparent','光标':'default',
})} }}

{前缀}.tab.tabQuiet .tabTitle,
{前缀}.tab.tabQuiet:hover .tabTitle,
{前缀}.tab.tabQuiet:focus-within .tabTitle{{ {样式({
    '遮罩图像':'none',
})} }}

{前缀}.addTab{{ {样式({
    '显示':'flex','弹性':'none','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'28{像素}','高度':f'28{像素}','内边距':0,
    '颜色':变量('dsw-alias-label-secondary'),'行高':1,
    '背景':'transparent','边框':'none',
    '边框圆角':变量('dsw-radius-sm'),'光标':'pointer',
})} }}

{前缀}.addTab:hover{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.iconButton{{ {样式({
    '显示':'inline-flex','弹性':'none','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'28{像素}','高度':f'28{像素}','内边距':f'6{像素}',
    '颜色':变量('dsw-alias-label-secondary'),'行高':1,
    '背景':'transparent','边框':'none',
    '边框圆角':变量('dsw-radius-sm'),'光标':'pointer',
})} }}

{前缀}.iconButton svg{{ {样式({
    '宽度':f'15{像素}','高度':f'15{像素}',
})} }}

{前缀}.iconButton:hover:not(:disabled){{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.iconButton:disabled{{ {样式({
    '不透明度':0.4,'光标':'default',
})} }}

{前缀}.dockTipHost{{ {样式({'显示':'contents'})} }}

{前缀}.dockTip{{ {样式({
    '定位':'fixed','层叠顺序':120,
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'8{像素}',
    '宽度':'max-content','最大宽度':f'min(50{视口宽}, calc(100{视口宽} - 24{像素}))',
    '内边距':f'3{像素} 7{像素}',
    '边框圆角':变量('dsw-radius-sm'),
    '背景':变量('dsw-alias-tooltip-bg'),
    '颜色':变量('dsw-alias-tooltip-label'),
    '字号':f'13{像素}','行高':f'20{像素}','空白':'nowrap',
    '指针事件':'none','不透明度':0,
    '过渡':f'opacity {120*毫秒} ease-out',
})} }}

{前缀}.dockTipHost:hover > .dockTip,
{前缀}.dockTipHost:focus-within > .dockTip{{ {样式({'不透明度':1})} }}

{前缀}.menu{{ {样式({
    '定位':'fixed','层叠顺序':70,'显示':'flex','弹性方向':'column',
    '最小宽度':f'96{像素}','内边距':f'4{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':变量('dsw-radius-md'),
})} }}

{前缀}.menuVeil{{ {样式({
    '定位':'fixed','内嵌':0,'层叠顺序':69,'背景':'transparent',
})} }}

{前缀}.menuItem{{ {样式({
    '内边距':f'4{像素} 7{像素}',
    '颜色':变量('dsw-alias-label-primary'),
    '字号':'calc(var(--dsh-content-font-size-secondary, 13px) - 1px)',
    '文本对齐':'left','背景':'transparent','边框':'none',
    '边框圆角':变量('dsw-radius-md'),'光标':'pointer',
})} }}

{前缀}.menuItem:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.dockHint{{ {样式({
    '定位':'fixed','层叠顺序':10,'显示':'flex','盒模型':'border-box',
    '内边距':f'8{像素}','指针事件':'none',
})} }}

{前缀}.dockHintCard{{ {样式({
    '显示':'flex','弹性':'1 1 auto','弹性方向':'column','间距':f'8{像素}',
    '交叉轴对齐':'center','主轴对齐':'center',
    '宽度':'100%','高度':'100%','盒模型':'border-box',
    '最小宽度':0,'最小高度':0,'内边距':f'12{像素}','溢出':'hidden',
    '颜色':变量('dsw-alias-label-secondary'),
    '背景':'color-mix(in srgb, var(--dsw-alias-brand-primary-new-colorprimary-new-color) 8%, transparent)',
    '边框':f'1.5{像素} dashed var(--dsw-alias-brand-primary-new-colorprimary-new-color)',
    '边框圆角':变量('dsw-radius-lg'),
    '过渡':f'color {120*毫秒} ease-out, background-color {120*毫秒} ease-out, border-color {120*毫秒} ease-out',
    '动画':f'{提示入场} {140*毫秒} ease-out',
})} }}

{前缀}.dockHintCard svg{{ {样式({
    '弹性':'none','宽度':f'20{像素}','高度':f'20{像素}',
})} }}

{前缀}.dockHintLabel{{ {样式({
    '最大宽度':'100%','溢出':'hidden',
    '字号':'var(--dsh-content-font-size-secondary, 13px)',
    '字重':500,'行高':1.4,'空白':'nowrap','文本溢出':'ellipsis',
})} }}

@keyframes {提示入场}{{
    from{{ opacity: 0; transform: scale(0.98); }}
    to{{ opacity: 1; transform: none; }}
}}

:global(html[data-windows-titlebar]) {前缀}.float{{ {样式({
    变量('dsh-dockkit-float-top'):'calc(var(--dsh-windows-titlebar-height) + 20px)',
})} }}

:global(html[data-windows-titlebar][data-fullscreen]) {前缀}.float{{ {样式({
    变量('dsh-dockkit-float-top'):f'20{像素}',
})} }}

{前缀}.float{{ {样式({
    '定位':'fixed','显示':'flex','弹性方向':'column','溢出':'hidden',
    '背景':变量('dsw-alias-bg-layer-2'),
    '边框圆角':变量('dsw-radius-panel'),
    '盒阴影':悬浮阴影,
    '指针事件':'auto',
})} }}

{前缀}.floatHeader{{ {样式({
    '光标':'move','用户选择':'none',
})} }}

{前缀}.floatTitle{{ {样式({
    '弹性':'0 1 auto','光标':'inherit',
})} }}

{前缀}.tab.floatTitle:hover{{ {样式({'背景':'transparent'})} }}

{前缀}.dockGlyph{{ {样式({'变换':'scaleX(-1)'})} }}

{前缀}.floatBody{{ {样式({
    '弹性':'1 1 auto','最小高度':0,'溢出':'auto',
    变量('dsh-scrollbar-thumb'):'var(--dsw-alias-scrollbar-bg-l2)',
    变量('dsh-scrollbar-thumb-hover'):'var(--dsw-alias-scrollbar-hover-l2)',
})} }}

{前缀}.floatResize{{ {样式({
    '定位':'absolute','右':0,'下':0,
    '宽度':f'20{像素}','高度':f'20{像素}',
    '光标':'nwse-resize','触摸动作':'none',
})} }}

{前缀}.floatResize::after{{ {样式({
    '内容':"''",'定位':'absolute','右':f'4{像素}','下':f'4{像素}',
    '宽度':'calc(var(--dsw-radius-panel) - 4px)',
    '高度':'calc(var(--dsw-radius-panel) - 4px)',
    '右边框':f'1.5{像素} solid var(--dsw-alias-label-caption)',
    '下边框':f'1.5{像素} solid var(--dsw-alias-label-caption)',
    '右下圆角':'calc(var(--dsw-radius-panel) - 4px)',
    '不透明度':0,'过渡':f'opacity {120*毫秒} ease-out',
})} }}

{前缀}.float:hover .floatResize::after,
{前缀}.floatResize:active::after{{ {样式({'不透明度':1})} }}

{前缀}.floatResize:hover::after{{ {样式({
    '边框颜色':变量('dsw-alias-label-tertiary'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'停靠套件样式',
}]
