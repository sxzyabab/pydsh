'消息项的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','所有样式']

样式模块='message-item'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
/* User messages align their bubble and action row to the right. */
{前缀}.userRow{{ {样式({
    '显示':'flex','弹性方向':'column','交叉轴对齐':'flex-end','间距':f'6{像素}',
})} }}

{前缀}.userStack{{ {样式({
    '显示':'flex','弹性方向':'column','交叉轴对齐':'flex-end',
    '间距':f'8{像素}','最小宽度':0,
    '最大宽度':'min(calc(var(--dsh-chat-content-width, 748px) * 0.702), 82%)',
})} }}

{前缀}.bubble{{ {样式({
    '最大宽度':'100%',
    '背景':变量('dsw-specific-bubble'),
    '边框圆角':变量('dsw-radius-xl'),
    '内边距':f'10{像素} 16{像素}',
    '字号':'var(--dsh-content-font-size, 14px)',
    '行高':'calc(22px + var(--dsh-content-font-delta, 0px))',
    '颜色':变量('dsw-alias-label-primary'),
    '空白':'pre-wrap','断词':'break-word',
})} }}

{前缀}.referenceSummary{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':'var(--dsh-content-font-size-secondary, 13px)',
    '行高':'calc(18px + var(--dsh-content-font-delta-secondary, 0px))',
})} }}

{前缀}.contextRow{{ {样式({'内边距':f'2{像素} 0'})} }}

{前缀}.compactionRow{{ {样式({
    变量('dsh-compaction-header-height'):'calc(24px + var(--dsh-content-font-delta, 0px))',
    '内边距':f'2{像素} 0',
})} }}

{前缀}.compactionButton{{ {样式({
    '显示':'flex','交叉轴对齐':'center','宽度':'100%',
    '高度':变量('dsh-compaction-header-height'),
    '最小宽度':0,'内边距':0,'边框':'none',
    '边框圆角':变量('dsw-radius-sm'),
    '背景':'none','颜色':变量('dsw-alias-label-tertiary'),
    '过渡':f'color {100*毫秒} ease',
    '字体':'inherit','文本对齐':'left',
})} }}

{前缀}.compactionRow:has({前缀}.compactionBody) {前缀}.compactionButton{{ {样式({
    '定位':'sticky','上':0,'层叠顺序':7,
    '边框圆角':0,'背景':变量('dsw-alias-bg-base'),
})} }}

{前缀}.compactionBody :has(> [data-code-block-banner]){{ {样式({
    '上':变量('dsh-compaction-header-height'),
})} }}

{前缀}.compactionRow:has({前缀}.compactionBody) {前缀}.compactionButton:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover-solid'),
})} }}

{前缀}.compactionButton:not(:disabled){{ {样式({'光标':'pointer'})} }}

{前缀}.compactionButton:hover{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.compactionButton:not(:disabled):hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.compactionLeading{{ {样式({
    '弹性':'none','显示':'inline-grid','放置项目':'center',
    '宽度':'calc(16px + var(--dsh-content-font-delta, 0px))',
    '高度':'calc(16px + var(--dsh-content-font-delta, 0px))',
    '右外边距':f'6{像素}','颜色':'inherit',
})} }}

{前缀}.compactionLeading svg{{ {样式({
    '宽度':'calc(14px + var(--dsh-content-font-delta, 0px))',
    '高度':'calc(14px + var(--dsh-content-font-delta, 0px))',
})} }}

{前缀}.compactionContextIcon,{前缀}.compactionDisclosureIcon{{ {样式({
    '显示':'inline-flex','网格区域':'1 / 1',
    '交叉轴对齐':'center','主轴对齐':'center',
})} }}

{前缀}.compactionDisclosureIcon{{ {样式({'不透明度':0})} }}

{前缀}.compactionButton:not(:disabled):hover {前缀}.compactionContextIcon,
{前缀}.compactionButton:not(:disabled):focus-visible {前缀}.compactionContextIcon{{ {样式({
    '不透明度':0,
})} }}

{前缀}.compactionButton:not(:disabled):hover {前缀}.compactionDisclosureIcon,
{前缀}.compactionButton:not(:disabled):focus-visible {前缀}.compactionDisclosureIcon{{ {样式({
    '不透明度':1,
})} }}

{前缀}.compactionTitle{{ {样式({
    '弹性':'none',
    '字号':'var(--dsh-content-font-size-secondary, 13px)',
    '行高':'calc(24px + var(--dsh-content-font-delta, 0px))',
    '颜色':'inherit',
})} }}

{前缀}.compactionSep{{ {样式({
    '弹性':'none','宽度':f'2{像素}','高度':f'2{像素}',
    '外边距':f'0 8{像素}','边框圆角':f'1{像素}',
    '背景':变量('dsw-alias-label-caption'),
})} }}

{前缀}.compactionSummary{{ {样式({
    '弹性':'1 1 auto','最小宽度':0,'溢出':'hidden','颜色':'inherit',
    '字号':'var(--dsh-content-font-size-secondary, 13px)',
    '行高':'calc(24px + var(--dsh-content-font-delta, 0px))',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.compactionBody{{ {样式({
    '内边距':'4px 0 4px calc(22px + var(--dsh-content-font-delta, 0px))',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':'var(--dsh-content-font-size-secondary, 13px)',
    '行高':'calc(24px + var(--dsh-content-font-delta, 0px))',
})} }}

{前缀}.retryRow{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':'var(--dsh-content-font-size-secondary, 13px)',
    '行高':'calc(20px + var(--dsh-content-font-delta-secondary, 0px))',
})} }}

{前缀}.retrySummary{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center',
    '宽度':'fit-content','最大宽度':'100%',
    '内边距':f'2{像素} 0','间距':f'7{像素}',
    '边框圆角':变量('dsw-radius-sm'),
    '颜色':'inherit','光标':'pointer',
    '列表样式':'none','用户选择':'none',
})} }}

{前缀}.retrySummary::-webkit-details-marker{{ {样式({'显示':'none'})} }}

{前缀}.retrySummary::after{{ {样式({
    '弹性':'none','宽度':f'6{像素}','高度':f'6{像素}',
    '右外边距':f'2{像素}',
    '右边框':'1.5px solid currentcolor',
    '下边框':'1.5px solid currentcolor',
    '内容':"''",
    '变换':'rotate(-45deg)',
    '过渡':f'transform {120*毫秒} ease',
})} }}

{前缀}.retrySummary:hover{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

@media (prefers-reduced-motion: reduce){{
    {前缀}.compactionButton{{ {样式({'过渡':'none'})} }}
}}

{前缀}.retrySummary:focus-visible{{ {样式({
    '轮廓':'1.5px solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'2{像素}',
})} }}

{前缀}.retryText{{ {样式({
    '最小宽度':0,'溢出换行':'anywhere',
})} }}

{前缀}.retryRow[open] {前缀}.retrySummary::after{{ {样式({
    '变换':'rotate(45deg)',
})} }}

{前缀}.retryDetails{{ {样式({
    '显示':'grid','间距':f'2{像素}',
    '上外边距':f'3{像素}','左内边距':f'14{像素}',
    '溢出换行':'anywhere',
    '字号':'var(--dsh-content-font-size-secondary, 13px)',
    '行高':'calc(18px + var(--dsh-content-font-delta-secondary, 0px))',
})} }}

{前缀}.retryDetailLabel{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.turnErrorRow{{ {样式({
    '显示':'grid',
    '网格列模板':f'10{像素} minmax(0, 1fr) auto',
    '间距':f'8{像素}','交叉轴对齐':'start',
    '内边距':f'2{像素} 0',
    '字号':'var(--dsh-content-font-size-secondary, 13px)',
    '行高':'calc(20px + var(--dsh-content-font-delta-secondary, 0px))',
})} }}

{前缀}.turnErrorDot{{ {样式({'上外边距':f'5{像素}'})} }}

{前缀}.turnErrorCopy{{ {样式({
    '最小宽度':0,'溢出换行':'anywhere',
})} }}

{前缀}.turnErrorTitle{{ {样式({
    '右外边距':f'6{像素}',
    '颜色':变量('dsw-alias-state-error-primary'),
    '字重':600,
})} }}

{前缀}.turnErrorMessage{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.turnErrorCode{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
    '字体':变量('dsw-font-markdown-code-block-small'),
})} }}

{前缀}.maxTokensTitle{{ {样式({
    '右外边距':f'6{像素}',
    '颜色':变量('dsw-alias-state-warn-primary'),
    '字重':600,
})} }}

{前缀}.attachmentRow{{ {样式({
    '显示':'flex','弹性换行':'wrap','主轴对齐':'flex-end',
    '最大宽度':'100%','间距':f'8{像素}',
})} }}

{前缀}.fileCard{{ {样式({
    '显示':'inline-flex','弹性':f'0 0 240{像素}',
    '交叉轴对齐':'center','间距':f'10{像素}',
    '宽度':f'240{像素}','最小高度':f'64{像素}',
    '内边距':f'8{像素} 12{像素}',
    '边框':'0.5px solid var(--dsw-alias-border-l2, rgba(0, 0, 0, 0.12))',
    '边框圆角':变量('dsw-radius-lg'),
    '背景':'var(--dsw-specific-input-major, transparent)',
    '盒模型':'border-box',
})} }}

{前缀}.fileIcon{{ {样式({
    '弹性':'none','宽度':f'28{像素}','高度':f'28{像素}',
})} }}

{前缀}.fileContent{{ {样式({
    '显示':'flex','弹性':1,'弹性方向':'column','最小宽度':0,
})} }}

{前缀}.fileName{{ {样式({
    '溢出':'hidden','空白':'nowrap','文本溢出':'ellipsis',
    '颜色':变量('dsw-alias-label-primary'),
    '字号':f'14{像素}','字重':500,'行高':f'22{像素}',
})} }}

{前缀}.fileMeta{{ {样式({
    '溢出':'hidden','空白':'nowrap','文本溢出':'ellipsis',
    '颜色':'var(--dsw-alias-label-tertiary, rgba(0, 0, 0, 0.45))',
    '字号':f'12{像素}','行高':f'15{像素}',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'ui-chat-message-item',
}]
