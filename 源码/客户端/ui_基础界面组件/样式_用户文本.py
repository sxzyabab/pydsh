'用户文本的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='user-text'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.plainRun{{ {样式({
    '字号':'inherit','行高':'inherit',
})} }}

{前缀}.refChip{{ {样式({
    '显示':'inline','最大宽度':'100%','外边距':f'0 2{像素}',
    '颜色':变量('dsw-alias-state-business-primary'),
    '字重':500,'空白':'inherit','溢出换行':'anywhere','文本对齐':'inherit',
})} }}

{前缀}.slashChip{{ {样式({
    '字体族':变量('dsw-font-markdown-code-font-family'),
})} }}

{前缀}.refIcon{{ {样式({
    '宽度':'1em','高度':'1em','右外边距':f'4{像素}',
    '垂直对齐':'-0.125em',
})} }}

button{前缀}.refChip{{ {样式({
    '外边距':0,'内边距':0,'边框':'none','背景':'none',
    '字体':'inherit','光标':'pointer',
})} }}

button{前缀}.refChip:hover,button{前缀}.refChip:focus{{ {样式({
    '轮廓':'none',
    '文本装饰':'underline dotted var(--dsw-alias-link)',
    '下划线偏移':f'3{像素}',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'用户文本样式',
}]
