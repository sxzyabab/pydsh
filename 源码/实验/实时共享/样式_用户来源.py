'共享会话来源行的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='user-origin'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.origin{{ {样式({
    '自身交叉轴对齐':'flex-end','最大宽度':'100%','溢出':'hidden',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':'var(--dsh-content-font-size-secondary, 13px)',
    '行高':'calc(18px + var(--dsh-content-font-delta-secondary, 0px))',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'用户来源样式',
}]
