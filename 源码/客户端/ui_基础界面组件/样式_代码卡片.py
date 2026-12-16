'代码卡片的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='code-card'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.card{{ {样式({
    '定位':'relative','外边距':f'16{像素} 0',
    '颜色':变量('dsw-alias-label-primary'),
    '背景':变量('dsw-alias-markdown-code-block'),
    '边框圆角':变量('dsw-radius-lg'),
    '字体':变量('dsw-font-markdown-code-block'),
})} }}

{前缀}.header{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'space-between',
    '间距':f'12{像素}','内边距':f'10{像素} 18{像素} 8{像素} 22{像素}',
    '背景':'var(--dsl-code-block-background, var(--dsw-alias-markdown-code-block))',
    '左上圆角':'inherit','右上圆角':'inherit',
    '颜色':变量('dsw-alias-label-secondary'),
    '字体':f'11{像素}/18{像素} var(--dsw-font-family)',
})} }}

{前缀}.heading{{ {样式({
    '显示':'flex','交叉轴对齐':'baseline','间距':f'12{像素}',
    '最小宽度':0,
})} }}

{前缀}.language{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),'弹性':'none',
    '字体族':变量('ds-font-family-code'),
})} }}

{前缀}.title{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
    '溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.actions{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'4{像素}','弹性':'none',
})} }}

{前缀}.status{{ {样式({
    '右外边距':f'8{像素}','颜色':变量('dsw-alias-label-tertiary'),
    '空白':'nowrap',
})} }}

{前缀}.action{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'24{像素}','高度':f'24{像素}','内边距':0,'边框':0,
    '边框圆角':变量('dsw-radius-sm'),
    '颜色':变量('dsw-alias-label-secondary'),
    '背景':'transparent','光标':'pointer',
})} }}

{前缀}.action:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.action:focus-visible{{ {样式({
    '轮廓':f'1{像素} solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'2{像素}',
})} }}

{前缀}.body{{ {样式({
    '内边距':f'6{像素} 22{像素} 20{像素}',
    '字体':变量('dsw-font-markdown-code-block'),
    '水平溢出':'auto',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'代码卡片样式',
}]
