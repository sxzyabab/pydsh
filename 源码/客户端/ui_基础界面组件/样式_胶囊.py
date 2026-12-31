'胶囊的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='pill'
前缀=f'[data-dsh-css="{样式模块}"]'

#类型选择器在前，属性选择器接在它后面，所以 button 那几条把前缀写在 button 与类之间
样式文本=f'''
{前缀}.胶囊{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center',
    '间距':f'4{像素}','高度':f'24{像素}','内边距':f'0 8{像素}',
    '边框':'none','边框圆角':f'999{像素}','角形状':'round',
    '字号':f'12{像素}','行高':f'18{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
    '背景':变量('dsw-alias-bg-layer-2'),
})} }}

button{前缀}.胶囊{{ {样式({
    '最小高度':f'24{像素}','光标':'pointer',
})} }}

button{前缀}.胶囊:hover{{ {样式({'背景':变量('dsw-alias-interactive-bg-hover')})} }}

{前缀}.胶囊.选中,button{前缀}.胶囊.选中{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
    '背景':变量('dsw-alias-button-ghost-active-fill'),
    '盒阴影':'inset 0 0 0 1px var(--dsw-alias-button-ghost-active-border)',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'胶囊样式',
}]
