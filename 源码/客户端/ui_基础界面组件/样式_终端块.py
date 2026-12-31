'终端块的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='terminal'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.block{{ {样式({
    变量('dsl-terminal-radius'):'var(--dsw-radius-lg)',
    变量('dsl-terminal-line-height'):f'22{像素}',
    变量('dsl-terminal-font'):'var(--dsw-font-markdown-code-block)',
    变量('dsl-terminal-gutter'):f'30{像素}',
    '定位':'relative','外边距':f'16{像素} 0',
    '左内边距':'var(--dsl-terminal-gutter)',
    '颜色':变量('dsw-alias-label-primary'),
    '背景':变量('dsw-alias-markdown-code-block'),
    '边框圆角':'var(--dsl-terminal-radius)','溢出':'hidden',
})} }}

{前缀}.header{{ {样式({
    '显示':'flex','交叉轴对齐':'flex-start','间距':f'12{像素}',
    '左外边距':'calc(-1 * var(--dsl-terminal-gutter))',
    '内边距':f'9{像素} 14{像素} 9{像素} var(--dsl-terminal-gutter)',
    '左上圆角':'var(--dsl-terminal-radius)',
    '右上圆角':'var(--dsl-terminal-radius)',
    '最大高度':f'150{像素}','垂直溢出':'auto',
})} }}

{前缀}.header::-webkit-scrollbar-thumb{{ {样式({
    '边框':f'2{像素} solid transparent',
    '背景裁剪':'padding-box',
    '边框圆角':变量('dsw-radius-sm'),
})} }}

{前缀}.header::-webkit-scrollbar-track{{ {样式({
    '外边距':f'6{像素}',
})} }}

{前缀}.block[data-body] {前缀}.header{{ {样式({
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
})} }}

{前缀}.prompt{{ {样式({
    '显示':'flex','弹性方向':'column','最小宽度':0,'弹性':1,
    '字体':'var(--dsl-terminal-font)',
})} }}

{前缀}.promptLine{{ {样式({
    '定位':'relative','显示':'flex','交叉轴对齐':'baseline',
    '间距':f'8{像素}','最小宽度':0,
    '行高':'var(--dsl-terminal-line-height)',
})} }}

{前缀}.runState{{ {样式({
    '定位':'absolute',
    '左':'calc(-1 * var(--dsl-terminal-gutter) + 8px)',
    '上':'calc(var(--dsl-terminal-line-height) / 2)',
    '变换':'translateY(-50%)',
})} }}

{前缀}.runStateLabel{{ {样式({
    '定位':'absolute','宽度':f'1{像素}','高度':f'1{像素}',
    '溢出':'hidden','裁剪路径':'inset(50%)','空白':'nowrap',
})} }}

{前缀}.cwd{{ {样式({
    '弹性':'none','颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.command{{ {样式({
    变量('dsl-command-whitespace'):'var(--dsl-terminal-command-whitespace, pre)',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.status{{ {样式({
    '弹性':'none','定位':'sticky','上':0,
    '高度':'var(--dsl-terminal-line-height)',
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.copyButton{{ {样式({
    '弹性':'none','定位':'sticky','上':0,
    '背景颜色':变量('dsw-alias-markdown-code-block'),
    '边框':'none','内边距':0,'外边距':0,
    '颜色':变量('dsw-alias-label-secondary'),
    '光标':'pointer','字体':变量('dsw-font-xs-13'),
    '行高':'var(--dsl-terminal-line-height)',
})} }}

{前缀}.output{{ {样式({
    '最大高度':'var(--dsl-terminal-output-max-height, none)',
    '内边距':f'12{像素} 14{像素} 12{像素} 0',
    '字体':'var(--dsl-terminal-font)',
    '水平溢出':'auto','垂直溢出':'auto',
})} }}

{前缀}.output::-webkit-scrollbar-thumb{{ {样式({
    '边框':f'2{像素} solid transparent',
    '背景裁剪':'padding-box',
    '边框圆角':变量('dsw-radius-sm'),
})} }}

{前缀}.output::-webkit-scrollbar-track{{ {样式({
    '外边距':f'6{像素}',
})} }}

{前缀}.line{{ {样式({
    '最小高度':'var(--dsl-terminal-line-height)',
    '空白':'var(--dsl-terminal-line-whitespace, pre)',
    '溢出换行':'anywhere',
})} }}

{前缀}.expand{{ {样式({
    '显示':'block','宽度':'100%','内边距':0,'边框':'none',
    '背景颜色':'transparent','颜色':变量('dsw-alias-label-tertiary'),
    '光标':'pointer','字体':'inherit','文本对齐':'left',
})} }}

{前缀}.expand:hover{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.empty{{ {样式({
    '内边距':f'12{像素} 14{像素} 12{像素} 0',
    '字体':'var(--dsl-terminal-font)',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'终端块样式',
}]
