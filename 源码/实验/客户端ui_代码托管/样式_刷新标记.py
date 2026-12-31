'刷新标记的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='forge-refresh'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.glyph{{ {样式({'显示':'inline-flex'})} }}

{前缀}.glyph[data-turning]{{ {样式({
    '动画':'forge-refresh-turn 1s linear infinite',
})} }}

@keyframes forge-refresh-turn{{
    to{{ {样式({'变换':'rotate(360deg)'})} }}
}}

@media (prefers-reduced-motion: reduce){{
    {前缀}.glyph[data-turning]{{ {样式({
        '动画名称':'forge-refresh-dim',
    })} }}
}}

@keyframes forge-refresh-dim{{
    50%{{ {样式({'不透明度':0.4})} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'刷新标记样式',
}]
