'工具调用树的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='dsh-tool-tree'
前缀=f'[data-dsh-css="{样式模块}"]'

# 子调用缩进、程序头和省略行的类名规则，整段交给页面
样式文本=f'''
{前缀}.callRow{{ {样式({
    '边框圆角':变量('dsw-radius-sm'),
})} }}

{前缀}.subCalls{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'4{像素}',
    '外边距':f'4{像素} 0 2{像素} 22{像素}','左内边距':f'8{像素}',
    '左边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
})} }}

{前缀}.program{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'2{像素}',
})} }}

{前缀}.programHead{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'6{像素}',
    '最小高度':f'24{像素}',
})} }}

{前缀}.programTitle{{ {样式({
    '字号':f'14{像素}','行高':f'24{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.omission{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'6{像素}',
    '内边距':f'2{像素} 0','光标':'pointer',
    '字号':f'13{像素}','颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.omissionIcon{{ {样式({
    '显示':'inline-flex','弹性':'none',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'dsh-tool-tree',
}]
