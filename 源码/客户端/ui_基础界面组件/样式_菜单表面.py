'菜单表面的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='menu-surface'
前缀=f'[data-dsh-css="{样式模块}"]'

#进场、离场与替换三段过渡的时长由调用方按 data-menu-phase 写进这三个变量；
#没有给值时按上游同一组默认，40 / 80 / 10 毫秒
样式文本=f'''
{前缀}.surface,{前缀}.backing{{ {样式({
    '边框圆角':变量('dsw-radius-lg'),
})} }}

{前缀}.compact{{ {样式({
    '边框圆角':变量('dsw-radius-md'),
})} }}

:where({前缀}.surface){{ {样式({'定位':'relative'})} }}

/* 门户列脱离菜单根，脱离祖先层叠上下文；没有这层顺序就会被页面里 z-index 为正的卡片压住 */
{前缀}.surface.菜单列{{ {样式({'层叠顺序':1100})} }}

{前缀}.surface{{ {样式({
    '锚点名称':变量('dsh-menu-anchor'),
    '隔离':'isolate',
})} }}

/* 只滤背景，嵌套菜单与固定浮层不受祖先 backdrop 根影响 */
{前缀}.material{{ {样式({
    '定位':'absolute','内嵌':0,'层叠顺序':-1,
    '边框圆角':'inherit',
    '背景':变量('dsw-menu-surface-fill'),
    '背景滤镜':变量('dsw-menu-backdrop-filter'),
    '指针事件':'none',
})} }}

{前缀}.backing{{ {样式({'显示':'none'})} }}

/* Chromium 需要不透明像素才能模糊原生 vibrancy；锚点把背板钉在本菜单上 */
:global(html[data-platform='darwin']) {前缀}.backing{{ {样式({
    '显示':'block','定位':'fixed',
    '定位锚点':变量('dsh-menu-anchor'),
    '上':'anchor(top)','左':'anchor(left)',
    '宽度':f'anchor-size(width, 0{像素})',
    '高度':f'anchor-size(height, 0{像素})',
    '层叠顺序':-1,'背景':变量('dsw-alias-bg-base'),
    '指针事件':'none',
})} }}

/* 淡入淡出只作用在直接子节点与背板上：容器自身设不透明度会让材质层
   糊不到后面的页面。进场动画结束即释放合成层，嵌套菜单才跟着糊得上 */
{前缀}.surface[data-menu-phase='enter'] > *,
{前缀}.backing[data-menu-phase='enter']{{ {样式({
    '动画':'dsh-context-menu-in var(--dsh-menu-enter, 40ms) ease-out',
})} }}

{前缀}.surface[data-menu-phase='dismiss'] > *,
{前缀}.backing[data-menu-phase='dismiss'],
{前缀}.surface[data-menu-phase='replace'] > *,
{前缀}.backing[data-menu-phase='replace']{{ {样式({
    '动画':'dsh-context-menu-out var(--dsh-menu-dismiss, 80ms) ease-in both',
})} }}

{前缀}.surface[data-menu-phase='replace'] > *,
{前缀}.backing[data-menu-phase='replace']{{ {样式({
    '动画时长':'var(--dsh-menu-replace, 10ms)',
})} }}

@keyframes dsh-context-menu-in{{
    from{{ {样式({'不透明度':0})} }}
    to{{ {样式({'不透明度':1})} }}
}}

@keyframes dsh-context-menu-out{{
    from{{ {样式({'不透明度':1})} }}
    to{{ {样式({'不透明度':0})} }}
}}

@media (prefers-reduced-motion: reduce){{
    {前缀}.surface[data-menu-phase] > *,
    {前缀}.backing[data-menu-phase]{{ {样式({'动画时长':'0ms'})} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'菜单表面样式',
}]
