'命令输入视图的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='goal-command-input'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.row{{ {样式({
    '显示':'flex','弹性方向':'column',
    '交叉轴对齐':'flex-end','间距':f'6{像素}',
})} }}

/* 对齐用户气泡：525/748 占比，会话外回落 748 */
{前缀}.stack{{ {样式({
    '显示':'flex','弹性方向':'column',
    '交叉轴对齐':'flex-end','最小宽度':0,
    '最大宽度':'min(calc(var(--dsh-chat-content-width, 748px) * 0.702), 82%)',
})} }}

{前缀}.bubble{{ {样式({
    '最大宽度':'100%','内边距':f'10{像素} 16{像素}',
    '溢出换行':'anywhere',
    '边框圆角':变量('dsw-radius-xl'),
    '背景':变量('dsw-specific-bubble'),
    '颜色':变量('dsw-alias-label-primary'),
    '字号':'var(--dsh-content-font-size, 14px)',
    '行高':'calc(22px + var(--dsh-content-font-delta, 0px))',
    '空白':'pre-wrap',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'命令输入视图样式',
}]
