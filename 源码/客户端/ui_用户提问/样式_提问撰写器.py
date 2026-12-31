'提问撰写器的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','所有样式']

样式模块='QuestionComposer'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.frame{{ {样式({
    '显示':'flex','主轴对齐':'center',
    '内边距':'6px calc(var(--dsh-composer-side-clearance) + 16px) 10px',
})} }}

{前缀}.card{{ {样式({
    '显示':'flex','弹性方向':'column','宽度':'100%',
    '最大宽度':变量('dsh-chat-content-width'),
    '最大高度':'min(60vh, 520px)',
    '内边距':f'0 0 10{像素}','边框':0,
    变量('dsw-elevation-stroke-color'):'var(--dsw-alias-border-l2-darkmode-thin)',
    '边框圆角':变量('dsw-radius-xl'),
    '背景':变量('dsw-specific-input-major'),
    '盒阴影':变量('dsw-elevation-panel'),
    '颜色':变量('dsw-alias-label-primary'),'溢出':'hidden',
    变量('dsh-scrollbar-thumb'):'var(--dsw-alias-scrollbar-bg-l2)',
    变量('dsh-scrollbar-thumb-hover'):'var(--dsw-alias-scrollbar-hover-l2)',
})} }}

{前缀}.card,{前缀}.card *{{ {样式({'盒模型':'border-box'})} }}

{前缀}.cardMinimized{{ {样式({'最大高度':'none'})} }}

{前缀}.cardMinimized {前缀}.header{{ {样式({'下内边距':f'14{像素}'})} }}

{前缀}.headerActions{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'4{像素}','弹性收缩':0,
})} }}

{前缀}.waitButton{{ {样式({'空白':'nowrap'})} }}

{前缀}.waitStatus{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
    '字号':f'12{像素}','行高':f'24{像素}','空白':'nowrap',
})} }}

{前缀}.header{{ {样式({
    '显示':'flex','交叉轴对齐':'flex-start','主轴对齐':'space-between',
    '间距':f'16{像素}','弹性收缩':0,
    '内边距':f'20{像素} 16{像素} 0 24{像素}',
})} }}

{前缀}.headingBlock{{ {样式({'最小宽度':0})} }}

{前缀}.eyebrow{{ {样式({
    '下外边距':f'5{像素}','颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'11{像素}','行高':f'16{像素}',
})} }}

{前缀}.title{{ {样式({
    '外边距':0,'字号':f'16{像素}','行高':f'22{像素}','字重':500,
})} }}

{前缀}.detail{{ {样式({'外边距':f'0 2{像素} 8{像素}'})} }}

{前缀}.footerActions{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'12{像素}','弹性收缩':0,
})} }}

{前缀}.pager{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'6{像素}','弹性收缩':0,
})} }}

{前缀}.progress{{ {样式({
    '内边距':f'0 4{像素}','颜色':变量('dsw-alias-label-secondary'),
    '字号':f'14{像素}','行高':f'24{像素}','字重':500,
    '空白':'nowrap','词间距':f'-2{像素}',
})} }}

{前缀}.iconButton{{ {样式({
    '显示':'grid','项目简写对齐':'center',
    '宽度':f'24{像素}','高度':f'24{像素}','内边距':0,
    '边框':'none','边框圆角':f'999{像素}','角形状':'round',
    '背景':'transparent','颜色':变量('dsw-alias-label-tertiary'),
    '光标':'pointer',
})} }}

{前缀}.iconButton:hover:not(:disabled){{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.iconButton:disabled{{ {样式({
    '颜色':变量('dsw-alias-label-dimmed'),'光标':'default',
})} }}

{前缀}.body{{ {样式({
    '显示':'flex','弹性':'1 1 auto','弹性方向':'column',
    '最小高度':0,'垂直溢出':'auto','过度滚动行为':'contain',
})} }}

{前缀}.options{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'1{像素}',
    '外边距':f'8{像素} 0 0','内边距':f'4{像素} 12{像素}',
})} }}

{前缀}.option{{ {样式({
    '显示':'flex','交叉轴对齐':'flex-start','间距':f'8{像素}',
    '宽度':'100%','最小高度':f'40{像素}','弹性收缩':0,
    '内边距':f'8{像素} 12{像素} 8{像素} 8{像素}',
    '边框':f'1{像素} solid transparent',
    '边框圆角':变量('dsw-radius-md'),
    '背景':'transparent','颜色':'inherit','文本对齐':'left',
    '光标':'pointer',
    '过渡':f'background-color {120*毫秒} ease, border-color {120*毫秒} ease',
})} }}

{前缀}.option:hover:not(:disabled),{前缀}.optionSelected{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.optionSelected{{ {样式({
    '边框颜色':变量('dsw-alias-border-l2'),
})} }}

{前缀}.option:disabled{{ {样式({'光标':'default'})} }}

{前缀}.number{{ {样式({
    '显示':'grid','项目简写对齐':'center','弹性':'0 0 20px',
    '宽度':f'20{像素}','高度':f'20{像素}','上外边距':f'2{像素}',
    '边框圆角':变量('dsw-radius-xs'),
    '背景':变量('dsw-alias-bg-overlay'),
    '颜色':变量('dsw-alias-label-secondary'),
    '字号':f'12{像素}','字重':500,'行高':f'18{像素}',
})} }}

{前缀}.checkbox{{ {样式({
    '显示':'grid','项目简写对齐':'center','弹性':'0 0 20px',
    '宽度':f'20{像素}','高度':f'20{像素}','上外边距':f'2{像素}',
})} }}

{前缀}.checkbox::before{{ {样式({
    '内容':"''",'网格区域':'1 / 1',
    '宽度':f'14{像素}','高度':f'14{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':变量('dsw-radius-xs'),
    '过渡':f'background-color {120*毫秒} ease, border-color {120*毫秒} ease',
})} }}

{前缀}.checkbox > svg{{ {样式({'网格区域':'1 / 1'})} }}

{前缀}.checkboxChecked{{ {样式({
    '颜色':变量('dsw-alias-label-primary-foreground'),
})} }}

{前缀}.checkboxChecked::before{{ {样式({
    '边框颜色':变量('dsw-alias-label-primary'),
    '背景':变量('dsw-alias-label-primary'),
})} }}

{前缀}.optionCopy{{ {样式({'最小宽度':0,'弹性':1})} }}

{前缀}.optionLine{{ {样式({
    '显示':'flex','交叉轴对齐':'baseline','弹性换行':'wrap',
    '间距':f'2{像素} 6{像素}',
})} }}

{前缀}.optionLabel{{ {样式({
    '字号':f'14{像素}','行高':f'24{像素}','字重':500,
})} }}

{前缀}.badge{{ {样式({
    '内边距':f'0 4{像素}','边框圆角':变量('dsw-radius-xs'),
    '背景':变量('dsw-specific-sidebar-nav-item-active-accent'),
    '颜色':变量('dsw-alias-button-info-fill'),
    '字号':f'11{像素}','行高':f'18{像素}','字重':600,
})} }}

{前缀}.description{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'14{像素}','行高':f'24{像素}','字重':400,
})} }}

{前缀}.reviewNote{{ {样式({
    '外边距':0,'内边距':f'8{像素} 12{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'14{像素}','行高':f'24{像素}',
})} }}

{前缀}.customRow{{ {样式({
    '显示':'flex','交叉轴对齐':'flex-start','间距':f'8{像素}',
    '宽度':'100%','最小高度':f'40{像素}','弹性收缩':0,
    '内边距':f'8{像素} 12{像素} 8{像素} 8{像素}',
    '边框':f'1{像素} solid transparent',
    '边框圆角':变量('dsw-radius-md'),
    '过渡':f'background-color {120*毫秒} ease, border-color {120*毫秒} ease',
})} }}

{前缀}.customRow:hover,{前缀}.customRow:focus-within:not({前缀}.customRowYielded),{前缀}.customRowActive{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.customRow:focus-within:not({前缀}.customRowYielded),{前缀}.customRowActive{{ {样式({
    '边框颜色':变量('dsw-alias-border-l2'),
})} }}

{前缀}.field{{ {样式({
    '显示':'grid','最小宽度':0,
    变量('dsh-answer-field-padding'):0,
})} }}

{前缀}.field > *{{ {样式({
    '网格区域':'1 / 1','最小宽度':0,
    '内边距':'var(--dsh-answer-field-padding)',
    '字体':'inherit','字号':f'14{像素}','行高':f'24{像素}',
    '空白':'pre-wrap','断词':'break-word','溢出换行':'anywhere',
})} }}

{前缀}.fieldMirror{{ {样式({
    '盒模型':'content-box','最大高度':f'144{像素}',
    '溢出':'hidden','可见性':'hidden',
})} }}

{前缀}.fieldInput{{ {样式({
    '调整大小':'none','垂直溢出':'auto','边框':'none','轮廓':'none',
    '背景':'transparent','颜色':变量('dsw-alias-label-primary'),
    '光标颜色':变量('dsw-alias-state-business-primary'),
})} }}

{前缀}.fieldInput::placeholder{{ {样式({
    '颜色':变量('dsw-alias-label-caption'),
})} }}

{前缀}.customInline{{ {样式({'弹性':1})} }}

{前缀}.customBlock{{ {样式({
    '最小高度':f'64{像素}','弹性收缩':0,'外边距':f'0 12{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':变量('dsw-radius-lg'),
    '背景':变量('dsw-alias-bg-module-platform'),
    变量('dsh-answer-field-padding'):f'8{像素} 12{像素}',
})} }}

{前缀}.customBlock:focus-within{{ {样式({
    '边框颜色':变量('dsw-alias-state-business-primary'),
})} }}

{前缀}.footer{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'space-between',
    '间距':f'12{像素}','弹性收缩':0,
    '上外边距':f'12{像素}','内边距':f'0 10{像素} 0 18{像素}',
})} }}

{前缀}.feedback{{ {样式({
    '弹性':1,'最小高度':f'16{像素}',
    '颜色':变量('dsw-alias-state-error-primary'),
    '字号':f'11{像素}','行高':f'16{像素}','文本对齐':'right',
})} }}

@media (max-width: 720px){{
    {前缀}.card{{ {样式({'边框圆角':变量('dsw-radius-xl')})} }}
    {前缀}.header{{ {样式({'内边距':f'10{像素} 12{像素} 0 18{像素}'})} }}
    {前缀}.options{{ {样式({'内边距':f'4{像素} 8{像素}'})} }}
    {前缀}.title{{ {样式({'字号':f'15{像素}','行高':f'21{像素}'})} }}
    {前缀}.option,{前缀}.customRow{{ {样式({'内边距':f'8{像素} 6{像素}'})} }}
    {前缀}.footer{{ {样式({
        '交叉轴对齐':'flex-end','内边距':f'0 10{像素}',
    })} }}
    {前缀}.footerActions{{ {样式({'弹性收缩':0})} }}
}}

@media (prefers-reduced-motion: reduce){{
    {前缀}.option,{前缀}.customRow{{ {样式({'过渡':'none'})} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'提问撰写器样式',
}]
