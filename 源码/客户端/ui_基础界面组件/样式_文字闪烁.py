'文字闪烁的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量

__all__=['样式模块','所有样式']

样式模块='shimmer'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root{{ {样式({
    '定位':'relative','显示':'inline-grid',
    '宽度':'max-content','最大宽度':'100%','最小宽度':0,
    '垂直对齐':'top','颜色':'inherit',
})} }}

{前缀}.content{{ {样式({
    '显示':'flex','交叉轴对齐':'center','最小宽度':0,
})} }}

{前缀}.text{{ {样式({'颜色':'inherit'})} }}

{前缀}.text[data-shimmer-text]::after{{ {样式({
    '内容':'attr(data-shimmer-text)',
})} }}

{前缀}.decoration{{ {样式({
    '定位':'absolute','内嵌':0,'溢出':'clip',
    '指针事件':'none','用户选择':'none',
})} }}

{前缀}.sweep{{ {样式({
    '定位':'absolute','内嵌':0,'溢出':'hidden',
    '颜色':变量('dsw-alias-label-shimmer'),
    '遮罩图像':'linear-gradient(105deg, transparent 0%, black 40% 60%, transparent 100%)',
    '变换':'translateX(-100%)',
    '动画名称':'dsh-row-shimmer-sweep',
})} }}

{前缀}.sweep *{{ {样式({'颜色':'inherit !important'})} }}

{前缀}.sweep [data-shimmer-decoration]{{ {样式({'背景':'currentColor'})} }}

{前缀}.highlight{{ {样式({
    '宽度':'100%','高度':'100%',
    '变换':'translateX(100%)',
    '动画名称':'dsh-row-shimmer-highlight',
})} }}

{前缀}.sweep,{前缀}.highlight{{ {样式({
    '动画时长':'1.5s','动画延迟':'0.3s',
    '动画时间函数':'steps(48, end)','动画迭代次数':'infinite',
})} }}

@keyframes dsh-row-shimmer-sweep{{
    0%{{ {样式({'变换':'translateX(-100%)'})} }}
    66.6667%, 100%{{ {样式({'变换':'translateX(100%)'})} }}
}}

@keyframes dsh-row-shimmer-highlight{{
    0%{{ {样式({'变换':'translateX(100%)'})} }}
    66.6667%, 100%{{ {样式({'变换':'translateX(-100%)'})} }}
}}

@media (prefers-reduced-motion: reduce){{
    {前缀}.decoration{{ {样式({'显示':'none'})} }}
    {前缀}.sweep,{前缀}.highlight{{ {样式({'动画':'none'})} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'文字闪烁样式',
}]
