'按钮的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='button'
前缀=f'[data-dsh-css="{样式模块}"]'

#按钮几何取自上游 figma Button：中号高 36、内边距 14、间距 4、圆角取中号
#高只给 md，基类不带高度，免得任何未标档位的按钮都被钉成 36
#CSS 文本里的注释一律写 /* */，井号在 CSS 里不是注释
样式文本=f'''
{前缀}.按钮{{ {样式({
    '盒模型':'border-box',
    '显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '间距':f'4{像素}','内边距':f'0 14{像素}','边框':'none',
    '边框圆角':变量('dsw-radius-md'),
    '背景':'transparent','盒阴影':'none',
    '颜色':变量('dsw-alias-label-primary'),
    '字号':f'14{像素}','行高':f'22{像素}','光标':'pointer',
})} }}

{前缀}.md{{ {样式({'高度':f'36{像素}'})} }}

{前缀}.按钮:disabled,{前缀}.按钮[aria-disabled='true']{{ {样式({
    '光标':'not-allowed','不透明度':0.4,
})} }}

/* 密集行用的紧凑高度。没有单独的 figma 节点，几何由本处定 */
{前缀}.sm{{ {样式({
    '高度':f'28{像素}','内边距':f'0 10{像素}',
    '边框圆角':变量('dsw-radius-sm'),
    '字号':f'12{像素}','行高':f'18{像素}',
})} }}

{前缀}.primary{{ {样式({
    '背景':变量('dsw-alias-button-primary-fill'),
    '颜色':变量('dsw-alias-label-primary-foreground'),
})} }}

@media (hover: hover){{
    {前缀}.primary:hover:not(:disabled){{ {样式({'背景':变量('dsw-alias-button-primary-hover')})} }}
    {前缀}.ghost:hover:not(:disabled){{ {样式({'背景':变量('dsw-alias-interactive-bg-hover')})} }}
    {前缀}.outline:hover:not(:disabled){{ {样式({'背景':变量('dsw-alias-interactive-bg-hover')})} }}
    {前缀}.toolbar:hover:not(:disabled){{ {样式({'背景':变量('dsw-alias-button-tool-bar-hover')})} }}
}}

{前缀}.ghost:active:not(:disabled){{ {样式({'背景':变量('dsw-alias-interactive-bg-active')})} }}

/* 描边留在盒内：0.5 的发丝边在半像素处会被裁掉一半，改用 inset 阴影画整圈 */
{前缀}.outline{{ {样式({
    '边框':f'0.5{像素} solid transparent',
    '背景':'transparent',
    '盒阴影':'inset 0 0 0 var(--dsh-hairline-width, 0.5px) var(--dsh-button-outline-color, var(--dsw-alias-border-l3))',
})} }}

{前缀}.toolbar{{ {样式({'背景':变量('dsw-alias-button-tool-bar-fill')})} }}

/* 图标是 svg 本身，尺寸由元素的 width/height 给；这里只管对齐，不压尺寸 */
{前缀}.材料图标{{ {样式({
    '显示':'inline-flex','弹性':'none',
    '交叉轴对齐':'center','主轴对齐':'center',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'按钮样式',
}]
