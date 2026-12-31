'统计对话框的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='stat-dialog'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.panel{{ {样式({
    '定位':'fixed','层叠顺序':1100,'盒模型':'border-box',
    '宽度':'max-content',
    '最小宽度':f'min(300{像素}, calc(100vw - 24{像素}))',
    '最大宽度':f'min(440{像素}, calc(100vw - 24{像素}))',
    '内边距':f'16{像素}','边框':0,
    '边框圆角':变量('dsw-radius-lg'),
    '背景':变量('dsw-specific-menu'),
    '背景滤镜':变量('dsw-menu-backdrop-filter'),
    变量('dsw-elevation-stroke-color'):'var(--dsw-alias-border-l1)',
    '盒阴影':变量('dsw-elevation-prominent'),
    '字号':f'12{像素}','行高':f'18{像素}',
    '颜色':变量('dsw-alias-label-secondary'),'光标':'default',
})} }}

{前缀}.title{{ {样式({
    '显示':'flex','主轴对齐':'space-between','间距':f'16{像素}',
    '下外边距':f'8{像素}','颜色':变量('dsw-alias-label-primary'),'字重':500,
})} }}

{前缀}.titleRule{{ {样式({
    '下外边距':f'10{像素}',
    '上边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
})} }}

{前缀}.titleValue{{ {样式({'数字变体':'tabular-nums'})} }}

{前缀}.titleLabel{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'6{像素}','最小宽度':0,
})} }}

{前缀}.titleLabel svg{{ {样式({
    '宽度':f'14{像素}','高度':f'14{像素}','弹性':'none',
})} }}

{前缀}.details{{ {样式({
    '显示':'grid',
    '网格列模板':f'minmax(76{像素}, auto) minmax(0, 1fr)',
    '间距':f'6{像素} 16{像素}','外边距':0,
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.details dt,{前缀}.details dd{{ {样式({
    '最小宽度':0,'外边距':0,
})} }}

{前缀}.details dd{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
    '数字变体':'tabular-nums','文本对齐':'right',
})} }}

{前缀}.details {前缀}.route{{ {样式({'溢出换行':'anywhere'})} }}

{前缀}.reasoning{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),'空白':'nowrap',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'ui-chat-stat-dialog',
}]
