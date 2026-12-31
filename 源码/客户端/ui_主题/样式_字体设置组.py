'字体设置组的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,像素

__all__=['样式模块','所有样式']

样式模块='font-settings'
前缀=f'[data-dsh-css="{样式模块}"]'

#分隔线归组所有，各行只画内部分隔。组只有一行，或者末行在第二子节点里时，末行不再画线
样式文本=f'''
{前缀}.group{{ {样式({
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
})} }}

{前缀}.group > :only-child,
{前缀}.group > :nth-child(2) > :last-child{{ {样式({
    '下边框':0,
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'字体设置组样式',
}]
