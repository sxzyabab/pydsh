'代码块的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='code-block'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.代码块{{ {样式({
    '定位':'relative','宽度':'100%','外边距':f'16{像素} 0',
    '颜色':变量('dsw-alias-label-primary'),
    '背景':变量('dsw-alias-markdown-code-block'),
    '边框圆角':变量('dsw-radius-lg'),'溢出':'hidden',
})} }}

{前缀}.代码横幅{{ {样式({
    '宽度':'100%','显示':'flex','交叉轴对齐':'center','主轴对齐':'space-between',
    '弹性换行':'nowrap','间距':f'12{像素}','内边距':f'9{像素} 14{像素}',
    '盒模型':'border-box',
    '背景':变量('dsw-alias-markdown-code-block-banner'),
})} }}

{前缀}.代码语言{{ {样式({
    '最小宽度':0,'溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
    '字体族':变量('ds-font-family-code'),
    '字号':f'11{像素}','行高':f'18{像素}',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

button{前缀}.代码复制{{ {样式({
    '高度':'auto','最小高度':0,'内边距':0,'边框':0,
    '背景':'transparent','盒阴影':'none','颜色':'inherit',
    '字号':f'11{像素}','行高':f'18{像素}','光标':'pointer',
})} }}

{前缀}.代码块 pre{{ {样式({
    '外边距':0,'内边距':f'16{像素}','水平溢出':'auto',
    '空白':'pre-wrap','断词':'break-all',
    '背景':变量('dsw-alias-markdown-code-block'),
    '字体':变量('dsw-font-markdown-code-block'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'代码块样式',
}]
