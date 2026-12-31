'推理行的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='reasoning-row'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root{{ {样式({'显示':'flex','弹性方向':'column'})} }}

{前缀}.root:not([data-expanded]){{ {样式({
    '包含':'size layout',
    '高度':'calc(24px + var(--dsh-content-font-delta, 0px))',
})} }}

{前缀}.row{{ {样式({'溢出':'hidden'})} }}

{前缀}.root[data-expanded] [data-open] [data-disclosure-header]{{ {样式({
    '定位':'sticky','上':0,'层叠顺序':1,
    '背景':变量('dsw-alias-bg-base'),
})} }}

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
    '行高':'calc(20px + var(--dsh-content-font-delta-secondary, 0px))',
    '空白':'nowrap',
})} }}

{前缀}.summaryText{{ {样式({
    '显示':'block','溢出':'hidden','文本溢出':'ellipsis',
})} }}

{前缀}.summary[data-streaming]{{ {样式({
    '遮罩图像':'linear-gradient(to right, black calc(100% - 48px), transparent)',
})} }}

{前缀}.summary[data-streaming] {前缀}.summaryText{{ {样式({
    '溢出':'visible','文本溢出':'clip',
})} }}

{前缀}.root:not([data-preview]) {前缀}.separator,{前缀}.root:not([data-preview]) {前缀}.summary{{ {样式({
    '显示':'none',
})} }}

{前缀}.thinkBody{{ {样式({
    '内边距':'4px 0 4px calc(22px + var(--dsh-content-font-delta, 0px))',
    '最小宽度':0,
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'ui-chat-reasoning-row',
}]
