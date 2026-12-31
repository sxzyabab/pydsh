'团队命令回执的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,像素

__all__=['样式模块','所有样式']

样式模块='agent-team-command'
前缀=f'[data-dsh-css="{样式模块}"]'

#与聊天里的命令披露头共用同一套行几何
样式文本=f'''
{前缀}.root{{ {样式({'显示':'flex','弹性方向':'column','最小宽度':0})} }}

{前缀}.row{{ {样式({
    '显示':'flex','交叉轴对齐':'center','最小宽度':0,
    '高度':'calc(24px + var(--dsh-content-font-delta, 0px))',
    '颜色':'var(--dsw-alias-label-tertiary)',
})} }}

{前缀}.row[role="button"]{{ {样式({'光标':'pointer'})} }}

{前缀}.leading{{ {样式({
    '显示':'inline-flex','弹性':'none',
    '宽度':'calc(16px + var(--dsh-content-font-delta, 0px))',
    '高度':'calc(16px + var(--dsh-content-font-delta, 0px))',
    '主轴对齐':'center','右外边距':f'6{像素}',
})} }}

{前缀}.title{{ {样式({
    '弹性':'none','字重':400,
    '字号':'var(--dsh-content-font-size-secondary, 13px)',
    '行高':'calc(24px + var(--dsh-content-font-delta, 0px))',
    '颜色':'inherit',
})} }}

{前缀}.separator{{ {样式({
    '弹性':'none','宽度':f'2{像素}','高度':f'2{像素}',
    '外边距':f'0 8{像素}','边框圆角':f'1{像素}',
    '背景':'var(--dsw-alias-label-caption)',
})} }}

{前缀}.summary{{ {样式({
    '弹性':'1 1 auto','最小宽度':0,'溢出':'hidden',
    '字号':'var(--dsh-content-font-size-secondary, 13px)',
    '行高':'calc(24px + var(--dsh-content-font-delta, 0px))',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.summary[data-error],{前缀}.body[data-error]{{ {样式({
    '颜色':'var(--dsw-alias-state-error-primary)',
})} }}

{前缀}.body{{ {样式({
    '最大高度':f'260{像素}','外边距':f'4{像素} 0 4{像素} 4{像素}',
    '内边距':f'12{像素} 16{像素}','溢出':'auto',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '边框圆角':'var(--dsw-radius-lg)',
    '背景':'var(--dsw-alias-markdown-code-block)',
    '颜色':'var(--dsw-alias-label-primary)',
    '字体':'var(--dsw-font-markdown-code-block-small)',
    '空白':'pre-wrap','溢出换行':'anywhere',
})} }}

{前缀}.visuallyHidden{{ {样式({
    '定位':'absolute','宽度':f'1{像素}','高度':f'1{像素}',
    '内边距':0,'外边距':f'-1{像素}','溢出':'hidden',
    '裁剪':'rect(0, 0, 0, 0)','空白':'nowrap','边框':0,
})} }}'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'智能体团队命令回执样式',
}]
