'消息图标动作的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','所有样式']

样式模块='message-icon-actions'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.actions{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
    '高度':'calc(28px + var(--dsh-content-font-delta, 0px))',
})} }}

{前缀}.timeStart{{ {样式({
    '右内边距':f'12{像素}',
    '字号':'var(--dsh-content-font-size-secondary, 13px)',
    '行高':'calc(24px + var(--dsh-content-font-delta, 0px))',
    '颜色':变量('dsw-alias-label-tertiary'),'空白':'nowrap',
})} }}

{前缀}.timeEnd{{ {样式({
    '字号':'calc(var(--dsh-content-font-size-secondary, 13px) - 1px)',
    '行高':'calc(24px + var(--dsh-content-font-delta, 0px))',
    '颜色':'inherit','空白':'nowrap',
})} }}

{前缀}.endInfo{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'8{像素}',
    '最小宽度':0,'左外边距':f'8{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

@media (hover: hover){{
    [data-actions-reveal='hover'] {前缀}.actions,:is([data-chat-flow-kind='user'], [data-chat-flow-kind='steering']):has(~ :is([data-chat-flow-kind='user'], [data-chat-flow-kind='steering'])) {前缀}.actions{{ {样式({
        '不透明度':0,'过渡':f'opacity {80*毫秒} ease',
    })} }}

    [data-actions-reveal='hover']:hover {前缀}.actions,[data-actions-reveal='hover']:focus-within {前缀}.actions,:is([data-chat-flow-kind='user'], [data-chat-flow-kind='steering']):has(~ :is([data-chat-flow-kind='user'], [data-chat-flow-kind='steering'])):hover {前缀}.actions,:is([data-chat-flow-kind='user'], [data-chat-flow-kind='steering']):has(~ :is([data-chat-flow-kind='user'], [data-chat-flow-kind='steering'])):focus-within {前缀}.actions{{ {样式({
        '不透明度':1,
    })} }}
}}

{前缀}.action{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':'calc(28px + var(--dsh-content-font-delta, 0px))',
    '高度':'calc(28px + var(--dsh-content-font-delta, 0px))',
    '内边距':f'6{像素}','边框':'none',
    '边框圆角':变量('dsw-radius-sm'),
    '背景':'transparent','颜色':变量('dsw-alias-label-tertiary'),
    '光标':'pointer',
})} }}

{前缀}.action svg{{ {样式({
    '宽度':'calc(15px + var(--dsh-content-font-delta, 0px))',
    '高度':'calc(15px + var(--dsh-content-font-delta, 0px))',
})} }}

{前缀}.actions[data-clock='end'] {前缀}.action svg{{ {样式({
    '宽度':'calc(17px + var(--dsh-content-font-delta, 0px))',
    '高度':'calc(17px + var(--dsh-content-font-delta, 0px))',
})} }}

{前缀}.action:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.action[data-unavailable]{{ {样式({
    '光标':'default','不透明度':0.4,
})} }}

{前缀}.action[data-unavailable]:hover{{ {样式({
    '背景':'transparent','颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.visuallyHidden{{ {样式({
    '定位':'absolute','宽度':f'1{像素}','高度':f'1{像素}',
    '溢出':'hidden','裁剪':'rect(0 0 0 0)','空白':'nowrap',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'ui-chat-message-icon-actions',
}]
