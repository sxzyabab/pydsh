'泛型命令卡的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='generic-command'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root{{ {样式({'显示':'flex','弹性方向':'column'})} }}

{前缀}.leading{{ {样式({'弹性收缩':0})} }}

{前缀}.title{{ {样式({'字重':400})} }}

{前缀}.separator{{ {样式({
    '弹性':'none','宽度':f'2{像素}','高度':f'2{像素}',
    '外边距':f'0 8{像素}','边框圆角':f'1{像素}',
    '背景':变量('dsw-alias-label-caption'),
})} }}

{前缀}.summary{{ {样式({
    '最小宽度':0,'溢出':'hidden','弹性':'1 1 auto',
    '字号':'var(--dsh-content-font-size-secondary, 13px)',
    '行高':'calc(24px + var(--dsh-content-font-delta, 0px))',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.summary[data-error],{前缀}.body[data-error]{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.body{{ {样式({
    '最大高度':f'260{像素}','外边距':f'4{像素} 0 4{像素} 4{像素}',
    '内边距':f'12{像素} 16{像素}','溢出':'auto',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '边框圆角':变量('dsw-radius-lg'),
    '背景':变量('dsw-alias-markdown-code-block'),
    '颜色':变量('dsw-alias-label-primary'),
    '字体':变量('dsw-font-markdown-code-block-small'),
    '空白':'pre-wrap',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'ui-chat-generic-command',
}]
