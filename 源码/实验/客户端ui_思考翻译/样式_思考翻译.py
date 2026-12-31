'思考翻译的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素#样式构造与尺寸变量

__all__=['样式模块','所有样式']

样式模块='思考翻译'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.toolbar{{ {样式({
    '显示':'flex','交叉轴对齐':'center','弹性换行':'wrap',
    '间距':f'4{像素}','最小高度':f'28{像素}','下外边距':f'4{像素}',
})} }}

{前缀}.toolbar > .viewToggle{{ {样式({
    '行起始外边距':f'-10{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.toolbar > .viewToggle:hover:not(:disabled),
{前缀}.toolbar > .viewToggle:active:not(:disabled),
{前缀}.toolbar > .viewToggle:focus-visible:not(:disabled){{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.failure{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
    '字号':'var(--dsh-content-font-size-secondary, 13px)',
})} }}

{前缀}.field{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'8{像素}',
})} }}

{前缀}.field label{{ {样式({
    '字号':f'13{像素}','颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.field select{{ {样式({
    '最小高度':f'32{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':变量('dsw-radius-md'),
    '背景':变量('dsw-alias-bg-base'),
    '颜色':变量('dsw-alias-label-primary'),
    '内边距':f'0 8{像素}','字体':'inherit',
})} }}

{前缀}.notice{{ {样式({
    '外边距':0,'字号':f'13{像素}','行高':f'20{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.spinner{{ {样式({
    '动画':'cot-translation-spin 1s linear infinite',
})} }}

@keyframes cot-translation-spin{{ to{{ {样式({'变换':'rotate(360deg)'})} }} }}

@media (prefers-reduced-motion: reduce){{
    {前缀}.spinner{{ {样式({'动画':'none'})} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'思考翻译样式',
}]
