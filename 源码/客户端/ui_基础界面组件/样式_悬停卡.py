'悬停卡的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='hover-card'
前缀=f'[data-dsh-css="{样式模块}"]'

#锚是调用方的既有节点，卡片由渲染器挂到 body，位置由 Python 写内联锚点样式。
#这里只管卡片自身的盒与配色，盒子按设计稿 244 宽、12/16 内边距
样式文本=f'''
{前缀}.悬停卡锚{{ {样式({
    '定位':'relative','显示':'block',
})} }}

{前缀}.悬停卡{{ {样式({
    '定位':'fixed','层叠顺序':100,
    '盒模型':'border-box',
    '宽度':f'244{像素}','内边距':f'12{像素} 16{像素}',
    '边框圆角':变量('dsw-radius-lg'),
    '背景':变量('dsw-alias-hovercard-bg'),
    '盒阴影':变量('dsw-shadow-lv3'),
})} }}

{前缀}.悬停卡[hidden]{{ {样式({'显示':'none'})} }}

/* 卡片浮在原生拖拽区之上时仍要能点，否则复制钮按不动 */
:global(:where(html[data-platform='darwin'])) {前缀}.悬停卡{{ {样式({
    '-webkit-app-region':'no-drag',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'悬停卡样式',
}]
