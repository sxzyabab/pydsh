'入口菜单的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,像素

__all__=['样式模块','所有样式']

样式模块='entry-menu'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.entryName{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
})} }}

{前缀}.entryTitle{{ {样式({
    '最小宽度':0,'溢出换行':'anywhere','空白':'normal',
})} }}

{前缀}.activeMark{{ {样式({
    '弹性':'none','左外边距':'auto',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'入口菜单样式',
}]
