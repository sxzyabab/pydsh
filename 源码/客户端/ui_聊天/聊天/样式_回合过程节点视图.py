'回合过程节点视图的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','所有样式']

样式模块='turn-process'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root{{ {样式({
    '盒模型':'border-box','显示':'flex','交叉轴对齐':'center',
    '宽度':'100%','最小宽度':0,
    '高度':'calc(33px + var(--dsh-content-font-delta, 0px))',
    '内边距':f'0 0 8{像素}','边框':'none',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '背景':'none','颜色':变量('dsw-alias-label-tertiary'),
    '字体':'inherit','字号':'var(--dsh-content-font-size, 14px)',
    '光标':'pointer','文本对齐':'left',
    '过渡':f'color {100*毫秒} ease',
})} }}

{前缀}.root:disabled{{ {样式({'光标':'default'})} }}

{前缀}.root:hover:not(:disabled){{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.chevron{{ {样式({
    '弹性':'none','宽度':f'14{像素}','高度':f'14{像素}',
    '左外边距':f'4{像素}','颜色':'inherit',
    '过渡':f'transform {100*毫秒} ease',
})} }}

{前缀}.root[data-open] {前缀}.chevron{{ {样式({
    '变换':'rotate(180deg)',
})} }}

{前缀}.label{{ {样式({
    '最小宽度':0,'溢出':'hidden','字号':'inherit',
    '行高':'calc(24px + var(--dsh-content-font-delta, 0px))',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.durationNumber{{ {样式({
    '字体族':变量('ds-font-family-code'),
    '数字变体':'tabular-nums',
})} }}

@media (prefers-reduced-motion: reduce){{
    {前缀}.root,{前缀}.chevron{{ {样式({'过渡':'none'})} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'ui-chat-turn-process',
}]
