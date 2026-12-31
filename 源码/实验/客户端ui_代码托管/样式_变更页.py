'变更页的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='forge-changes'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root{{ {样式({
    '容器':'forge-changes / inline-size',
    变量('forge-changes-bg'):变量('dsw-alias-bg-base'),
    变量('forge-fill'):变量('dsw-static-neutral-50'),
    变量('forge-diff-empty'):'color-mix(in srgb, var(--dsw-alias-interactive-bg-hover) 50%, transparent)',
    '显示':'flex','弹性方向':'column','高度':'100%','最小高度':0,
    '背景':变量('forge-changes-bg'),
    '颜色':变量('dsw-alias-label-primary'),
    '字号':f'12{像素}','行高':f'18{像素}',
})} }}

body[data-ds-dark-theme] {前缀}.root{{ {样式({
    变量('forge-fill'):变量('dsw-static-neutral-850'),
})} }}

{前缀}.header{{ {样式({
    '显示':'flex','弹性':'none','交叉轴对齐':'center','间距':f'8{像素}',
    '盒模型':'border-box','最小高度':f'44{像素}',
    '内边距':f'0 8{像素} 0 14{像素}',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
})} }}

{前缀}.headerIcon{{ {样式({
    '显示':'inline-flex','弹性':'none',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.headerTitle{{ {样式({
    '最小宽度':0,'溢出':'hidden','字号':f'13{像素}','字重':500,
    '行高':f'20{像素}','文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.headerNumber{{ {样式({
    '弹性':'none','颜色':变量('dsw-alias-label-tertiary'),
    '字体族':变量('ds-font-family-code'),
})} }}

{前缀}.headerNote{{ {样式({
    '最小宽度':0,'溢出':'hidden',
    '颜色':变量('dsw-alias-label-secondary'),
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.headerEnd{{ {样式({'弹性':'none','左外边距':'auto'})} }}

{前缀}.toolbar{{ {样式({
    '显示':'flex','弹性':'none','交叉轴对齐':'center','间距':f'4{像素}',
    '盒模型':'border-box','最小高度':f'38{像素}','内边距':f'0 8{像素}',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
})} }}

{前缀}.select{{ {样式({
    '显示':'inline-flex','弹性':'0 1 auto','交叉轴对齐':'center',
    '间距':f'4{像素}','盒模型':'border-box','最小宽度':0,
    '高度':f'28{像素}','内边距':f'0 6{像素} 0 8{像素}','边框':0,
    '边框圆角':变量('dsw-radius-sm'),'背景':'transparent',
    '颜色':变量('dsw-alias-label-primary'),'光标':'pointer',
    '字体':'inherit','空白':'nowrap',
})} }}

{前缀}.tools{{ {样式({
    '显示':'inline-flex','弹性':'none','交叉轴对齐':'center',
    '间距':f'2{像素}','左外边距':'auto',
})} }}

{前缀}.tool{{ {样式({
    '显示':'inline-flex','弹性':'none','交叉轴对齐':'center',
    '主轴对齐':'center','宽度':f'28{像素}','高度':f'28{像素}',
    '内边距':0,'边框':0,'边框圆角':变量('dsw-radius-sm'),
    '背景':'transparent','颜色':变量('dsw-alias-label-secondary'),
    '光标':'pointer',
})} }}

{前缀}.tool[aria-pressed='true']{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.notice{{ {样式({
    '显示':'flex','弹性':'none','交叉轴对齐':'center','间距':f'8{像素}',
    '内边距':f'8{像素} 14{像素}',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
    '背景':变量('forge-fill'),
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.body{{ {样式({'显示':'flex','弹性':1,'最小高度':0})} }}

{前缀}.treeToggle{{ {样式({'显示':'none'})} }}

@container forge-changes (min-width: 760px){{
    {前缀}.treeToggle{{ {样式({'显示':'inline-flex'})} }}
}}

{前缀}.files{{ {样式({
    '弹性':1,'最小宽度':0,'最小高度':0,'溢出':'auto',
})} }}

{前缀}.file{{ {样式({
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
})} }}

{前缀}.fileHeader{{ {样式({
    '定位':'sticky','上':0,'层叠顺序':1,
    '显示':'flex','交叉轴对齐':'center','间距':f'6{像素}',
    '盒模型':'border-box','最小高度':f'36{像素}',
    '内边距':f'0 4{像素} 0 8{像素}',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
    '背景':变量('forge-changes-bg'),
})} }}

{前缀}.fileToggle{{ {样式({
    '显示':'inline-flex','弹性':'none','交叉轴对齐':'center',
    '主轴对齐':'center','宽度':f'20{像素}','高度':f'24{像素}',
    '内边距':0,'边框':0,'背景':'transparent',
    '颜色':变量('dsw-alias-label-tertiary'),'光标':'pointer',
})} }}

{前缀}.badge{{ {样式({
    '弹性':'none','最大宽度':'50%','溢出':'hidden',
    '内边距':f'0 6{像素}','边框圆角':f'4{像素}',
    '背景':变量('forge-fill'),
    '颜色':变量('dsw-alias-label-secondary'),
    '字号':f'11{像素}','行高':f'18{像素}',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.code{{ {样式({
    '水平溢出':'auto','字体':'var(--dsw-font-markdown-code-block)',
})} }}

{前缀}.line{{ {样式({
    '显示':'grid',
    '网格列模板':'var(--forge-number-width, 3.5em) var(--forge-number-width, 3.5em) 1.4em minmax(0, 1fr)',
    '盒模型':'border-box','最小高度':f'22{像素}',
    '行高':f'22{像素}','空白':'pre',
})} }}

{前缀}.pair{{ {样式({
    '显示':'grid','网格列模板':'minmax(0, 1fr) minmax(0, 1fr)',
    '最小高度':f'22{像素}','行高':f'22{像素}','空白':'pre',
})} }}

{前缀}.cell{{ {样式({
    '显示':'grid',
    '网格列模板':'var(--forge-number-width, 3.5em) minmax(0, 1fr)',
    '盒模型':'border-box','最小宽度':0,
})} }}

{前缀}.number{{ {样式({
    '盒模型':'border-box','右内边距':f'6{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
    '文本对齐':'right','用户选择':'none',
})} }}

{前缀}.text{{ {样式({'内边距':f'0 16{像素} 0 6{像素}'})} }}

{前缀}.add{{ {样式({'背景':变量('dsw-alias-file-diff-added-bg')})} }}

{前缀}.del{{ {样式({'背景':变量('dsw-alias-file-diff-deleted-bg')})} }}

{前缀}.gap,
{前缀}.fileNote{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'6{像素}',
    '盒模型':'border-box','宽度':'100%','最小高度':f'26{像素}',
    '外边距':0,'内边距':f'0 12{像素}','边框':0,
    '背景':变量('forge-fill'),
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'12{像素}','行高':f'18{像素}','文本对齐':'left',
})} }}

{前缀}.gap{{ {样式({'光标':'pointer'})} }}

{前缀}.local{{ {样式({
    '最小宽度':0,'边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':变量('dsw-radius-md'),
    '背景':变量('dsw-alias-bg-layer-1'),
})} }}

{前缀}.localHead{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
    '最小宽度':0,'内边距':f'8{像素} 12{像素} 2{像素} 6{像素}',
})} }}

{前缀}.localToggle{{ {样式({
    '显示':'inline-flex','弹性':'none','交叉轴对齐':'center',
    '间距':f'6{像素}','最小高度':f'26{像素}','内边距':f'0 6{像素}',
    '边框':0,'边框圆角':变量('dsw-radius-sm'),'背景':'transparent',
    '颜色':变量('dsw-alias-label-primary'),'光标':'pointer',
    '字体':'inherit','字重':500,
})} }}

{前缀}.localRefs{{ {样式({
    '最小宽度':0,'左外边距':'auto','溢出':'hidden',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字体族':变量('ds-font-family-code'),'字号':f'12{像素}',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.localRow{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
    '内边距':f'4{像素} 10{像素} 10{像素} 12{像素}',
    '字号':f'12{像素}',
})} }}

{前缀}.localView{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'8{像素}',
    '最小宽度':0,'最小高度':f'28{像素}','内边距':f'0 6{像素}',
    '边框':0,'背景':'transparent',
    '颜色':变量('dsw-alias-label-secondary'),'光标':'pointer',
    '字体':'inherit',
})} }}

{前缀}.localFiles{{ {样式({
    '外边距':0,'内边距':f'4{像素} 6{像素} 8{像素}',
    '上边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '列表样式':'none',
})} }}

{前缀}.localFile{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
    '盒模型':'border-box','宽度':'100%','最小高度':f'28{像素}',
    '内边距':f'0 6{像素}','边框':0,'背景':'transparent',
    '颜色':变量('dsw-alias-label-primary'),'光标':'pointer',
    '字体':'inherit','文本对齐':'left',
})} }}

{前缀}.code[data-wrap] .line,
{前缀}.code[data-wrap] .pair{{ {样式({'空白':'pre-wrap'})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'变更页样式',
}]
