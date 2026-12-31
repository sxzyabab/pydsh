'模型选择的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','所有样式']

样式模块='model-select'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root{{ {样式({
    '定位':'relative','最小宽度':'0',
})} }}

/* Figma 313:14108 ToggleButton: 13/20 regular secondary label, 4px gap. */
{前缀}.trigger{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'4{像素}',
    '最小宽度':'0','最大宽度':f'220{像素}',
    '最大宽度':'min(360px, 45cqw)',
    '高度':f'28{像素}','内边距':f'0 4{像素} 0 8{像素}',
    '边框':'none','边框圆角':变量('dsw-radius-sm'),
    '轮廓':'none','背景':'transparent',
    '颜色':变量('dsw-alias-label-secondary'),
    '字号':f'13{像素}','行高':f'20{像素}','字重':400,'光标':'pointer',
})} }}

{前缀}.trigger:hover:not(:disabled){{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.trigger:focus-visible:not([data-selection-focus]){{ {样式({
    '盒阴影':'0 0 0 2px var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
})} }}

{前缀}.trigger:disabled{{ {样式({
    '颜色':变量('dsw-alias-label-dimmed'),'光标':'default',
})} }}

{前缀}.triggerLabel{{ {样式({
    '最小宽度':'0','溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.triggerEffort{{ {样式({
    '弹性收缩':1000,'最小宽度':'0','溢出':'hidden',
    '文本溢出':'ellipsis','空白':'nowrap',
    '颜色':变量('dsw-alias-label-caption'),
})} }}

{前缀}.triggerIcon{{ {样式({
    '显示':'var(--dsh-composer-model-icon-display, none)','弹性':'0 0 auto',
})} }}

{前缀}.triggerLabel,{前缀}.triggerEffort{{ {样式({
    '显示':'var(--dsh-composer-model-text-display, block)',
})} }}

{前缀}.chevron{{ {样式({
    '弹性':'0 0 auto','颜色':变量('dsw-alias-label-caption'),
    '过渡':f'transform {120*毫秒} ease',
})} }}

{前缀}.chevronOpen{{ {样式({
    '变换':'rotate(180deg)',
})} }}

{前缀}.menu{{ {样式({
    '定位':'fixed','层叠顺序':1100,
    '显示':'flex','弹性方向':'column',
    '宽度':'max-content',
    '最小宽度':'min(240px, calc(100vw - 32px))',
    '最大宽度':'min(420px, calc(100vw - 32px))',
    '最大高度':'min(360px, calc(100vh - 96px))',
    '溢出':'hidden','内边距':f'4{像素}','边框':0,
    变量('dsw-elevation-stroke-color'):变量('dsw-alias-border-l1'),
    '盒阴影':变量('dsw-elevation-prominent'),
    '颜色':变量('dsw-alias-label-primary'),
    变量('dsh-scrollbar-thumb'):变量('dsw-alias-scrollbar-bg-l2'),
    变量('dsh-scrollbar-thumb-hover'):变量('dsw-alias-scrollbar-hover-l2'),
})} }}

{前缀}.status,{前缀}.empty{{ {样式({
    '内边距':f'8{像素}','颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'12{像素}','行高':f'18{像素}',
})} }}

{前缀}.error,{前缀}.warning{{ {样式({
    '显示':'flex','交叉轴对齐':'flex-start','主轴对齐':'space-between',
    '间距':f'6{像素}','下外边距':f'3{像素}','内边距':f'6{像素} 7{像素}',
    '边框圆角':变量('dsw-radius-md'),
    '背景':变量('dsw-alias-interactive-bg-hover-danger'),
    '颜色':变量('dsw-alias-state-error-primary'),
    '字号':f'11{像素}','行高':f'16{像素}',
})} }}

{前缀}.warning{{ {样式({
    '背景':变量('dsw-alias-bg-module-platform'),
    '颜色':变量('dsw-alias-state-warn-label'),
})} }}

{前缀}.retry{{ {样式({
    '弹性':'0 0 auto','内边距':0,'边框':'none','背景':'transparent',
    '颜色':'inherit','字体':'inherit','字重':600,'光标':'pointer',
})} }}

{前缀}.searchRow{{ {样式({
    '定位':'relative','弹性收缩':0,'外边距':f'2{像素} 0 3{像素}',
})} }}

{前缀}.searchRow {前缀}.search{{ {样式({
    '显示':'flex','高度':'auto','内边距':f'5{像素} 7{像素}',
    '边框':'0 solid transparent','边框圆角':变量('dsw-radius-md'),
    '背景':'transparent',
})} }}

{前缀}.searchRow {前缀}.searchWithQuery{{ {样式({
    '右内边距':f'34{像素}',
})} }}

{前缀}.searchClear{{ {样式({
    '定位':'absolute','上':'50%','右':f'4{像素}','变换':'translateY(-50%)',
    '显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'24{像素}','高度':f'24{像素}','内边距':0,'边框':'none',
    '边框圆角':'50%','角形状':'round','背景':'transparent',
    '颜色':变量('dsw-alias-label-secondary'),'光标':'pointer',
})} }}

{前缀}.searchClear:hover,{前缀}.searchClear:focus-visible{{ {样式({
    '轮廓':'none','背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.searchRow {前缀}.search:focus-within{{ {样式({
    '边框颜色':'transparent',
})} }}

{前缀}.searchRow {前缀}.search input{{ {样式({
    '内边距':0,'字号':f'12{像素}','行高':'normal',
})} }}

{前缀}.searchRow {前缀}.search input::placeholder{{ {样式({
    '颜色':变量('dsw-alias-label-caption'),
})} }}

{前缀}.groups{{ {样式({
    '最小高度':'0','垂直溢出':'auto',
})} }}

{前缀}.option{{ {样式({
    '盒模型':'border-box','显示':'flex','交叉轴对齐':'center','间距':f'6{像素}',
    '宽度':'auto','最小宽度':'100%','最小高度':f'34{像素}',
    '内边距':f'5{像素} 7{像素}','边框':'none','边框圆角':变量('dsw-radius-md'),
    '轮廓':'none','背景':'transparent','颜色':'inherit',
    '文本对齐':'left','光标':'pointer',
})} }}

{前缀}.option:not({前缀}.modelOption):hover:not(:disabled),{前缀}.option:focus-visible,{前缀}.optionActive:not(:disabled){{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.selected{{ {样式({'背景':'transparent'})} }}

{前缀}.option:disabled{{ {样式({
    '颜色':变量('dsw-alias-label-dimmed'),'光标':'default',
})} }}

{前缀}.optionCopy{{ {样式({
    '显示':'flex','弹性':1,'弹性方向':'column','最小宽度':'0',
})} }}

{前缀}.modelName{{ {样式({
    '溢出':'hidden','颜色':'inherit','字号':f'13{像素}','行高':f'18{像素}',
    '字重':400,'文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.modelMetrics{{ {样式({
    '溢出':'hidden','颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'11{像素}','行高':f'16{像素}',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.check{{ {样式({
    '显示':'grid','项目简写对齐':'center','弹性':'0 0 14px',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.check svg{{ {样式({
    '宽度':f'14{像素}','高度':f'14{像素}',
})} }}

{前缀}.cell{{ {样式({
    '盒模型':'border-box','显示':'flex','交叉轴对齐':'center','间距':f'6{像素}',
    '宽度':'auto','最小宽度':'100%','高度':f'34{像素}',
    '内边距':f'0 8{像素}','边框':'none','边框圆角':变量('dsw-radius-md'),
    '背景':'transparent','颜色':变量('dsw-alias-label-primary'),
    '字号':f'13{像素}','行高':f'20{像素}','光标':'pointer',
    '文本对齐':'left','轮廓':'none',
})} }}

{前缀}.cell:hover,{前缀}.cell:focus-visible{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.cellLabel{{ {样式({
    '弹性':'0 0 auto','空白':'nowrap',
})} }}

{前缀}.cellValue{{ {样式({
    '弹性':'1 1 auto','最小宽度':'0','溢出':'hidden',
    '文本溢出':'ellipsis','空白':'nowrap','文本对齐':'right',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.cellChevron{{ {样式({
    '弹性':'0 0 auto','宽度':f'12{像素}','高度':f'12{像素}',
    '颜色':变量('dsw-alias-menu-icon'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'模型选择样式',
}]
