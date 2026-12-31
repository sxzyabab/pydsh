'助手Markdown的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='assistant-markdown'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root{{ {样式({
    '显示':'flex','弹性方向':'column',
    '字号':'var(--dsh-content-font-size, 14px)',
    '行高':'calc(24px + var(--dsh-content-font-delta, 0px))',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.body{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'16{像素}',
})} }}

{前缀}.body :global(.md-table-wide){{ {样式({
    变量('dsh-table-spare'):'max(0px, calc((100cqw - var(--dsh-chat-content-width)) / 2))',
    变量('dsh-table-lead'):'calc(var(--dsh-table-spare) + min(var(--dsh-chat-content-width), 100cqw) - 100%)',
    '盒模型':'border-box',
    '宽度':'calc(100% + var(--dsh-table-lead) + var(--dsh-table-spare))',
    '最大宽度':'none',
    '左外边距':'calc(-1 * var(--dsh-table-lead))',
    '左内边距':'var(--dsh-table-lead)',
})} }}

{前缀}.body :global(.md-table-wide) > table{{ {样式({
    '定位':'relative','层叠顺序':1,
})} }}

{前缀}.body > [data-turn-process-inline][hidden]{{ {样式({
    '下外边距':f'-16{像素}',
})} }}

{前缀}.stopped{{ {样式({
    '自身交叉轴对齐':'flex-start','内边距':f'0 6{像素}',
    '边框圆角':变量('dsw-radius-sm'),
    '背景':变量('dsw-alias-interactive-bg-hover'),
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'11{像素}','行高':f'18{像素}',
})} }}

{前缀}.actions{{ {样式({
    '上外边距':f'16{像素}','左外边距':f'-6{像素}',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'ui-chat-assistant-markdown',
}]
