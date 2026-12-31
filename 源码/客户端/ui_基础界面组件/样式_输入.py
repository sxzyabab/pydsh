'输入的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='输入'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.输入{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'6{像素}',
    '高度':f'32{像素}','内边距':f'0 8{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':变量('dsw-radius-md'),
    '背景':变量('dsw-alias-bg-layer-1'),
})} }}

{前缀}.输入:focus-within{{ {样式({
    '边框颜色':变量('dsw-alias-state-business-primary'),
})} }}

/* 图标是 svg 本身，尺寸由元素给；这里只管对齐与颜色 */
{前缀}.输入 .材料图标{{ {样式({
    '显示':'inline-flex',
    '交叉轴对齐':'center','主轴对齐':'center',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

input{前缀}.输入框{{ {样式({
    '弹性':1,'最小宽度':0,
    '边框':'none','轮廓':'none','背景':'transparent',
    '字号':f'14{像素}','行高':f'22{像素}',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

input{前缀}.输入框::placeholder{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

/* 触屏上 16px 起才不触发页面自动放大 */
@media (pointer: coarse){{
    input{前缀}.输入框{{ {样式({'字号':f'16{像素}'})} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'输入样式',
}]
