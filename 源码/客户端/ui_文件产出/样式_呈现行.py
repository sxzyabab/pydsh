'呈现行的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='PresentRow'
前缀=f'[data-dsh-css="{样式模块}"]'

#长工作区路径旁边仍要念得清状态，所以摘要行不折行、按剩余宽度收缩
样式文本=f'''
{前缀}.summary{{ {样式({
    '左外边距':f'8{像素}','显示':'flex','交叉轴对齐':'center',
    '间距':f'8{像素}','最小宽度':'0','颜色':'inherit','字号':f'12{像素}',
})} }}

{前缀}.summary > :first-child{{ {样式({'弹性收缩':'0'})} }}

{前缀}.paths{{ {样式({
    '溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.output{{ {样式({
    '外边距':f'8{像素} 0','内边距':f'12{像素}',
    '边框圆角':变量('dsw-radius-lg'),
    '背景':变量('dsw-alias-bg-layer-1'),
    '颜色':变量('dsw-alias-label-secondary'),
    '空白':'pre-wrap','溢出换行':'anywhere','字号':f'12{像素}',
})} }}

{前缀}.inspect{{ {样式({
    '自身交叉轴对齐':'flex-start','边框':'none','内边距':f'4{像素} 0',
    '背景':'transparent','颜色':变量('dsw-alias-link'),
    '字体':'inherit','字号':f'12{像素}','光标':'pointer',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'dsh-present-row',
}]
