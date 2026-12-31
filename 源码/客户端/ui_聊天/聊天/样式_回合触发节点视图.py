'回合触发节点视图的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','所有样式']

样式模块='turn-trigger'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root{{ {样式({
    '最小宽度':0,
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '边框圆角':变量('dsw-radius-xl'),
    '背景':'var(--dsw-alias-turn-trigger-bg, var(--dsw-alias-markdown-code-block))',
    '过渡':f'background-color {100*毫秒} ease',
})} }}

{前缀}.root:hover{{ {样式({
    '背景':'var(--dsw-alias-turn-trigger-bg-hover, var(--dsw-alias-interactive-bg-hover))',
})} }}

{前缀}.header{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'10{像素}',
    '宽度':'100%','内边距':f'12{像素} 16{像素}',
    '边框':0,'背景':'none',
    '颜色':变量('dsw-alias-label-tertiary'),
    '过渡':f'color {100*毫秒} ease',
    '字体':'inherit','文本对齐':'left','光标':'pointer',
})} }}

{前缀}.header:hover{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.icon{{ {样式({
    '显示':'inline-flex','弹性':'none','颜色':'inherit',
})} }}

{前缀}.title{{ {样式({
    '弹性':'none','字号':'var(--dsh-content-font-size, 14px)',
})} }}

{前缀}.time{{ {样式({
    '弹性':'none','左外边距':'auto','颜色':'inherit',
    '字体':变量('dsw-font-xxs-12'),
})} }}

{前缀}.chevron,{前缀}.openChevron{{ {样式({
    '弹性':'none','颜色':'inherit',
})} }}

{前缀}.openChevron{{ {样式({
    '变换':'rotate(180deg)',
})} }}

{前缀}.body{{ {样式({
    '内边距':f'0 16{像素} 12{像素} 40{像素}',
})} }}

{前缀}.explanation{{ {样式({
    '外边距':f'8{像素} 0',
    '颜色':变量('dsw-alias-label-secondary'),
    '字体':变量('dsw-font-xxs-12'),
})} }}

{前缀}.content{{ {样式({
    '最大高度':f'240{像素}','溢出':'auto',
    '空白':'pre-wrap','溢出换行':'anywhere',
    '字体':变量('dsw-font-xxs-12'),
})} }}

@media (prefers-reduced-motion: reduce){{
    {前缀}.root,{前缀}.header{{ {样式({'过渡':'none'})} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'ui-chat-turn-trigger',
}]
