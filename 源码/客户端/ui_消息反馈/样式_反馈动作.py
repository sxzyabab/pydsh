'反馈动作的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='message-feedback-actions'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
/* 跟宿主行动作同走 Settings 字号轴 */
{前缀}.action{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':'calc(28px + var(--dsh-content-font-delta, 0px))',
    '高度':'calc(28px + var(--dsh-content-font-delta, 0px))',
    '内边距':f'6{像素}','边框':'none',
    '边框圆角':变量('dsw-radius-sm'),
    '背景':'transparent',
    '颜色':变量('dsw-alias-label-tertiary'),
    '光标':'pointer',
})} }}

{前缀}.action svg{{ {样式({
    '宽度':'calc(15px + var(--dsh-content-font-delta, 0px))',
    '高度':'calc(15px + var(--dsh-content-font-delta, 0px))',
})} }}

{前缀}.action:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.action:disabled{{ {样式({
    '光标':'default','不透明度':0.4,
})} }}

{前缀}.action[data-active]{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.failure{{ {样式({
    '左内边距':f'4{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'13{像素}','行高':f'20{像素}',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'反馈动作样式',
}]
