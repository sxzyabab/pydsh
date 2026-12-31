'回合用量面板的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='turn-usage'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root{{ {样式({'显示':'inline-flex','最小宽度':0})} }}

{前缀}.root + {前缀}.root{{ {样式({'左外边距':f'-6{像素}'})} }}

{前缀}.trigger{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'4{像素}','最小宽度':0,
    '高度':'calc(28px + var(--dsh-content-font-delta, 0px))',
    '内边距':f'6{像素} 8{像素}','边框':'none',
    '边框圆角':变量('dsw-radius-sm'),
    '背景':'transparent','颜色':变量('dsw-alias-label-tertiary'),
    '字号':'calc(var(--dsh-content-font-size-secondary, 13px) - 1px)',
    '数字变体':'tabular-nums',
    '行高':'calc(24px + var(--dsh-content-font-delta, 0px))',
    '空白':'nowrap','光标':'pointer',
})} }}

{前缀}.label{{ {样式({
    '最小宽度':0,'溢出':'hidden','文本溢出':'ellipsis',
})} }}

{前缀}.trigger svg{{ {样式({
    '宽度':'calc(15px + var(--dsh-content-font-delta, 0px))',
    '高度':'calc(15px + var(--dsh-content-font-delta, 0px))',
    '弹性':'none',
})} }}

{前缀}.trigger:hover,{前缀}.trigger[aria-expanded='true']{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

@media (max-width: 480px){{
    {前缀}.trigger{{ {样式({
        '主轴对齐':'center',
        '宽度':'calc(28px + var(--dsh-content-font-delta, 0px))',
        '内边距':f'6{像素}',
    })} }}
    {前缀}.trigger {前缀}.label{{ {样式({'显示':'none'})} }}
    {前缀}.root + {前缀}.root{{ {样式({'左外边距':0})} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'ui-chat-turn-usage',
}]
