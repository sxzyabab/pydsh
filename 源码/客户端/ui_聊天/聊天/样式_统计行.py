'统计行的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='stats-pills'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.anchor{{ {样式({
    '显示':'inline-flex','最小宽度':0,
    '字号':'calc(var(--dsh-content-font-size-secondary, 13px) - 1px)',
    '行高':'calc(20px + var(--dsh-content-font-delta-secondary, 0px))',
})} }}

{前缀}.pill{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'6{像素}',
    '盒模型':'border-box','最大宽度':'100%',
    '内边距':f'1{像素} 8{像素}','边框':'none',
    '边框圆角':变量('dsw-radius-sm'),
    '背景':'transparent','颜色':变量('dsw-alias-label-tertiary'),
    '字体':'inherit','数字变体':'tabular-nums',
    '行高':'inherit','空白':'nowrap',
})} }}

{前缀}.pill svg{{ {样式({
    '宽度':f'14{像素}','高度':f'14{像素}','弹性':'none',
})} }}

button{前缀}.pill{{ {样式({'光标':'pointer'})} }}

button{前缀}.pill:hover,button{前缀}.pill[aria-expanded='true']{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.label{{ {样式({
    '最小宽度':0,'溢出':'hidden','文本溢出':'ellipsis',
})} }}

{前缀}.sep{{ {样式({
    '颜色':变量('dsw-alias-separator-primary'),
    '外边距':f'0 6{像素}',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'ui-chat-stats-pills',
}]
