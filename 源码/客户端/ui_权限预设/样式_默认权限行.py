'新会话默认权限行的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='permission-row'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.row{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
    '内边距':f'16{像素} 0',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
})} }}

{前缀}.rowText{{ {样式({
    '弹性':'1','最小宽度':'0','显示':'flex','弹性方向':'column',
    '间距':f'4{像素}','右内边距':f'48{像素}',
})} }}

{前缀}.title{{ {样式({
    '字号':f'14{像素}','字重':400,'行高':f'22{像素}',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.desc{{ {样式({
    '字号':f'12{像素}','字重':400,'行高':f'18{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.selector{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'12{像素}',
    '高度':f'36{像素}','内边距':f'0 14{像素}','边框':'none',
    '边框圆角':变量('dsw-radius-md'),
    '背景':变量('dsw-alias-bg-module-platform'),
    '字体':'inherit','字号':f'14{像素}','行高':f'22{像素}',
    '颜色':变量('dsw-alias-label-primary'),'光标':'pointer',
})} }}

{前缀}.selector:hover:not(:disabled){{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.selector:disabled{{ {样式({'光标':'default'})} }}

{前缀}.chevron{{ {样式({'弹性':'none'})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'默认权限行样式',
}]
