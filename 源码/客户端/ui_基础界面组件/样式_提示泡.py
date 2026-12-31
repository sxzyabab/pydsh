'提示泡的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒,视口宽,视口高

__all__=['样式模块','所有样式']

样式模块='tooltip'
前缀=f'[data-dsh-css="{样式模块}"]'

#固定位 shrink-to-fit 只量 left 到视口边，靠右锚会提前折行；max-content 按文案量宽，
#上限半屏再减两侧留白。位置与对齐由 Python 写入的内联锚点样式给出，这里不再用 transform 位移
样式文本=f'''
{前缀}.bubble{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'safe center','间距':f'8{像素}',
    '定位':'fixed','层叠顺序':100,
    '盒模型':'border-box',
    '宽度':'max-content',
    '最大宽度':f'min(50{视口宽}, calc(100{视口宽} - 24{像素}))',
    '最大高度':f'calc(100{视口高} - 24{像素})',
    '溢出':'auto',
    '内边距':f'3{像素} 7{像素}',
    '边框圆角':变量('dsw-radius-sm'),
    '背景':变量('dsw-alias-tooltip-bg'),
    '颜色':变量('dsw-alias-tooltip-label'),
    '字号':f'13{像素}','行高':f'20{像素}','空白':'pre-line',
    '溢出换行':'break-word','指针事件':'none',
    '动画':f'tooltip-in 150{毫秒} var(--ds-ease-in-out)',
})} }}

{前缀}.bubble[data-portal]{{ {样式({'层叠顺序':1100})} }}
{前缀}.bubble[data-pinned]{{ {样式({'指针事件':'auto'})} }}
{前缀}.bubble:not([data-shown]){{ {样式({'显示':'none'})} }}

/* 浮在原生拖拽区之上时仍要能点 */
:global(:where(html[data-platform='darwin'])) {前缀}.bubble{{ {样式({
    '-webkit-app-region':'no-drag',
})} }}

{前缀}.label{{ {样式({'最小宽度':0})} }}

/* 16px 键帽配 20px 行高，右侧多留 5px */
{前缀}.bubble[data-has-shortcut]{{ {样式({'行结束内边距':f'5{像素}'})} }}
{前缀}.bubble[data-has-shortcut]:not(:has({前缀}.label)){{ {样式({'内边距':f'3{像素}'})} }}

@keyframes tooltip-in{{
    from{{ {样式({'不透明度':0})} }}
}}

@media (prefers-reduced-motion: reduce){{
    {前缀}.bubble{{ {样式({'动画':'none'})} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'悬停提示样式',
}]
