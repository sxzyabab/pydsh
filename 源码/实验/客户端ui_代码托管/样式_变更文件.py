'变更文件的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='forge-changed-files'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root{{ {样式({
    '盒模型':'border-box','宽度':'100%','最小宽度':0,
    '显示':'flex','弹性方向':'column','最小高度':0,
    '颜色':变量('dsw-alias-label-primary'),'字号':f'12{像素}',
})} }}

{前缀}.search{{ {样式({'内边距':f'8{像素}'})} }}

{前缀}.rows{{ {样式({
    '溢出':'auto','最小高度':0,'内边距':f'0 4{像素} 6{像素}',
})} }}

{前缀}.row{{ {样式({
    '盒模型':'border-box','显示':'flex','交叉轴对齐':'center',
    '间距':f'6{像素}','宽度':'100%','最小宽度':0,
    '最小高度':f'30{像素}','内边距':f'4{像素} 6{像素}','边框':0,
    '边框圆角':变量('dsw-radius-sm'),'背景':'transparent',
    '颜色':'inherit','字体':'inherit','文本对齐':'start','光标':'pointer',
})} }}

{前缀}.row svg{{ {样式({'弹性':'none'})} }}

{前缀}.name{{ {样式({
    '弹性':1,'最小宽度':0,'溢出':'hidden',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.selected{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.chevron{{ {样式({'显示':'inline-flex','弹性':'0 0 12px'})} }}

{前缀}.collapsed{{ {样式({'变换':'rotate(-90deg)'})} }}

{前缀}.empty{{ {样式({
    '内边距':f'12{像素} 8{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.menu{{ {样式({'宽度':'min(360px, calc(100vw - 24px))'})} }}

{前缀}.trigger{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'4{像素}',
    '高度':f'28{像素}','内边距':f'0 8{像素}','边框':0,
    '边框圆角':变量('dsw-radius-sm'),'背景':'transparent',
    '颜色':变量('dsw-alias-label-primary'),
    '字体':'inherit','空白':'nowrap','光标':'pointer',
})} }}

{前缀}.trigger:disabled{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),'光标':'default',
})} }}

@media (hover: hover){{
    {前缀}.row:hover,
    {前缀}.trigger:hover:not(:disabled){{ {样式({
        '背景':变量('dsw-alias-interactive-bg-hover'),
    })} }}
}}

@media (pointer: coarse){{
    {前缀}.row{{ {样式({'最小高度':f'44{像素}'})} }}
    {前缀}.search input{{ {样式({'字号':f'16{像素}'})} }}
}}

{前缀}.searchInput{{ {样式({
    '盒模型':'border-box','宽度':'100%','最大宽度':'100%',
})} }}

{前缀}.searchInput input::placeholder{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'变更文件样式',
}]
