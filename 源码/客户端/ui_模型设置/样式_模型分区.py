'模型分区的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','所有样式']

样式模块='模型分区'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
/* Every color resolves through a --dsw-alias-* token. */

{前缀}.section{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'12{像素}',
    '最大宽度':f'720{像素}','颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.title{{ {样式({
    '外边距':0,'字号':f'16{像素}','行高':f'24{像素}','字重':500,
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.intro{{ {样式({
    '外边距':0,'字号':f'14{像素}','行高':f'22{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.notice{{ {样式({
    '外边距':0,'字号':f'12{像素}','行高':f'18{像素}',
    '颜色':变量('dsw-alias-state-warn-label'),
})} }}

{前缀}.savedNotice{{ {样式({
    '外边距':0,'字号':f'12{像素}','行高':f'18{像素}',
    '颜色':变量('dsw-alias-state-success-primary'),
})} }}

{前缀}.rows{{ {样式({
    '列表样式':'none','外边距':f'12{像素} 0 0','内边距':0,
    '显示':'flex','弹性方向':'column','间距':f'8{像素}',
})} }}

{前缀}.rowCard{{ {样式({
    '边框':f'0.5{像素} solid var(--dsw-alias-settings-card-stroke)',
    '背景':变量('dsw-alias-settings-card-fill'),
    '边框圆角':变量('dsw-radius-xl'),
    '内边距':f'12{像素} 14{像素}',
    '显示':'flex','弹性方向':'column','间距':f'12{像素}',
})} }}

{前缀}.rowHead{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'10{像素}',
})} }}

{前缀}.rowIdentity{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'6{像素}','最小宽度':'0',
})} }}

{前缀}.rowName{{ {样式({
    '字号':f'14{像素}','行高':f'22{像素}','字重':500,
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.rowTag{{ {样式({
    '弹性':'none','内边距':f'1{像素} 6{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
    '边框圆角':变量('dsw-radius-xs'),
    '字号':f'11{像素}','行高':f'16{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.credentialDot{{ {样式({
    '盒模型':'border-box','显示':'inline-block','弹性':'none',
    '宽度':f'8{像素}','高度':f'8{像素}','边框圆角':'50%','角形状':'round',
})} }}

{前缀}.credentialDotConfigured{{ {样式({
    '背景':变量('dsw-alias-state-success-primary'),
})} }}

{前缀}.credentialDotMissing{{ {样式({
    '背景':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.accountStatus{{ {样式({
    '显示':'inline-flex','弹性':'none','交叉轴对齐':'center','间距':f'6{像素}',
    '字号':f'13{像素}','行高':f'20{像素}',
    '颜色':变量('dsw-alias-state-success-primary'),
})} }}

{前缀}.rowActions{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'4{像素}','左外边距':'auto',
})} }}

{前缀}.primaryButton,{前缀}.secondaryButton,{前缀}.addButton{{ {样式({
    '盒模型':'border-box','显示':'inline-flex','交叉轴对齐':'center',
    '主轴对齐':'center','间距':f'4{像素}','高度':f'36{像素}',
    '内边距':f'0 14{像素}','边框':'none','边框圆角':变量('dsw-radius-md'),
    '字体':'inherit','字号':f'14{像素}','行高':f'22{像素}','光标':'pointer',
})} }}

{前缀}.primaryButton{{ {样式({
    '背景':变量('dsw-alias-button-primary-fill'),
    '颜色':变量('dsw-alias-label-primary-foreground'),
})} }}

{前缀}.primaryButton:hover:not(:disabled){{ {样式({
    '背景':变量('dsw-alias-button-primary-hover'),
})} }}

{前缀}.secondaryButton,{前缀}.addButton{{ {样式({
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
    '背景':'transparent','颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.secondaryButton:hover:not(:disabled),{前缀}.addButton:hover:not(:disabled){{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.secondaryButton:hover:not(:disabled){{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover-solid'),
})} }}

{前缀}.dangerButton{{ {样式({
    '盒模型':'border-box','显示':'inline-flex','交叉轴对齐':'center',
    '主轴对齐':'center','高度':f'36{像素}','内边距':f'0 14{像素}',
    '边框':'none','边框圆角':变量('dsw-radius-md'),'背景':'transparent',
    '颜色':变量('dsw-alias-state-error-primary'),
    '字体':'inherit','字号':f'14{像素}','行高':f'22{像素}','光标':'pointer',
})} }}

{前缀}.dangerButton:hover:not(:disabled){{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover-danger'),
})} }}

{前缀}.rowActions {前缀}.secondaryButton,{前缀}.rowActions {前缀}.dangerButton{{ {样式({
    '高度':f'28{像素}','内边距':f'0 10{像素}',
    '边框圆角':变量('dsw-radius-sm'),
    '字号':f'12{像素}','行高':f'18{像素}',
})} }}

{前缀}.primaryButton:disabled,{前缀}.secondaryButton:disabled,{前缀}.dangerButton:disabled,{前缀}.addButton:disabled,{前缀}.linkButton:disabled,{前缀}.addModelButton:disabled{{ {样式({
    '不透明度':0.4,'光标':'default',
})} }}

{前缀}.primaryButton:focus-visible,{前缀}.secondaryButton:focus-visible,{前缀}.dangerButton:focus-visible,{前缀}.addButton:focus-visible,{前缀}.linkButton:focus-visible,{前缀}.addModelButton:focus-visible,{前缀}.iconButton:focus-visible,{前缀}.customizedSummary:focus-visible{{ {样式({
    '轮廓':'none',
    '盒阴影':'0 0 0 2px var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
})} }}

{前缀}.editor{{ {样式({
    '边框圆角':变量('dsw-radius-lg'),
    '背景':变量('dsw-alias-bg-module-platform'),
    '内边距':f'14{像素} 16{像素}',
    '显示':'flex','弹性方向':'column','间距':f'14{像素}',
})} }}

{前缀}.editorHeader{{ {样式({
    '显示':'flex','交叉轴对齐':'baseline','间距':f'8{像素}',
})} }}

{前缀}.editorTitle{{ {样式({
    '字号':f'14{像素}','行高':f'22{像素}','字重':500,
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.editorRoute{{ {样式({
    '字号':f'12{像素}','行高':f'18{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.field{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'6{像素}',
})} }}

{前缀}.fieldLabel{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'10{像素}',
    '字号':f'12{像素}','行高':f'18{像素}','字重':500,
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.helpButton{{ {样式({
    '宽度':f'16{像素}','高度':f'16{像素}','内边距':0,
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
    '边框圆角':'50%','角形状':'round','背景':'transparent',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字体':'inherit','字号':f'11{像素}','行高':f'15{像素}',
    '文本对齐':'center','光标':'help',
})} }}

{前缀}.helpButton:hover,{前缀}.helpButton:focus-visible{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
    '边框颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.linkButton{{ {样式({
    '盒模型':'border-box','显示':'inline-flex','交叉轴对齐':'center',
    '高度':f'28{像素}','内边距':f'0 10{像素}','边框':'none',
    '边框圆角':变量('dsw-radius-sm'),'背景':'transparent',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字体':'inherit','字号':f'12{像素}','行高':f'18{像素}','光标':'pointer',
})} }}

{前缀}.linkButton:hover:not(:disabled){{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.advancedHint{{ {样式({
    '外边距':0,'字号':f'12{像素}','行高':f'18{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.editorActions{{ {样式({
    '显示':'flex','主轴对齐':'flex-end','间距':f'8{像素}',
})} }}

{前缀}.addBlock{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'12{像素}',
})} }}

{前缀}.addActions{{ {样式({'显示':'flex'})} }}

{前缀}.addButton{{ {样式({
    '弹性':'1 1 0','最小宽度':f'180{像素}','间距':f'6{像素}','高度':f'44{像素}',
    '边框':f'1{像素} dashed var(--dsw-alias-border-l3)',
    '边框圆角':变量('dsw-radius-lg'),
})} }}

{前缀}.addModes{{ {样式({
    '显示':'flex','弹性方向':'column','交叉轴对齐':'flex-start','间距':f'8{像素}',
})} }}

{前缀}.addPanel{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'14{像素}',
})} }}

{前缀}.addPanel[hidden]{{ {样式({'显示':'none'})} }}

{前缀}.addCard,{前缀}.setupCard{{ {样式({
    '边框圆角':变量('dsw-radius-lg'),
    '背景':变量('dsw-alias-bg-module-platform'),
    '内边距':f'14{像素} 16{像素}',
    '显示':'flex','弹性方向':'column','间距':f'14{像素}','列表样式':'none',
})} }}

{前缀}.addCard {前缀}.editor,{前缀}.setupCard {前缀}.editor{{ {样式({
    '背景':'none','内边距':0,
})} }}

{前缀}.customized{{ {样式({
    '上边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '上内边距':f'10{像素}',
})} }}

{前缀}.customizedSummary{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'6{像素}',
    '宽度':'fit-content','内边距':f'2{像素} 4{像素}','左外边距':f'-4{像素}',
    '边框圆角':变量('dsw-radius-sm'),'光标':'pointer',
    '字号':f'12{像素}','行高':f'18{像素}','字重':500,
    '颜色':变量('dsw-alias-label-secondary'),'列表样式':'none',
})} }}

{前缀}.customizedSummary::-webkit-details-marker{{ {样式({'显示':'none'})} }}

{前缀}.customizedSummary::before{{ {样式({
    '内容':"''",'宽度':f'5{像素}','高度':f'5{像素}',
    '右边框':f'1.5{像素} solid currentcolor',
    '下边框':f'1.5{像素} solid currentcolor',
    '变换':'rotate(-45deg) translate(-1px, -1px)',
    '过渡':f'transform {120*毫秒} ease',
})} }}

{前缀}.customized[open] > {前缀}.customizedSummary::before{{ {样式({
    '变换':'rotate(45deg) translate(-1px, -1px)',
})} }}

{前缀}.customizedSummary:hover{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.customizedBody{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'12{像素}','上内边距':f'12{像素}',
})} }}

{前缀}.modelCatalog{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'10{像素}','上内边距':f'12{像素}',
    '上边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
})} }}

{前缀}.modelCatalogHeading{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'2{像素}',
})} }}

{前缀}.modelCatalogTitle{{ {样式({
    '字号':f'12{像素}','行高':f'18{像素}','字重':500,
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.modelCatalogMeta,{前缀}.modelEmpty{{ {样式({
    '外边距':0,'颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'12{像素}','行高':f'18{像素}',
})} }}

{前缀}.modelList{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'8{像素}',
})} }}

{前缀}.modelListHead{{ {样式({
    '显示':'flex','交叉轴对齐':'flex-start','主轴对齐':'space-between','间距':f'12{像素}',
})} }}

{前缀}.modelEntry{{ {样式({
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':变量('dsw-radius-lg'),'内边距':f'6{像素}',
})} }}

{前缀}.modelRow{{ {样式({
    '显示':'grid',
    '网格列模板':'minmax(0, 1.4fr) minmax(0, 1fr) auto auto',
    '交叉轴对齐':'center','间距':f'6{像素}',
})} }}

{前缀}.iconButton{{ {样式({
    '盒模型':'border-box','显示':'inline-flex','交叉轴对齐':'center',
    '主轴对齐':'center','宽度':f'28{像素}','高度':f'28{像素}',
    '边框':'none','边框圆角':变量('dsw-radius-sm'),'背景':'transparent',
    '颜色':变量('dsw-alias-label-tertiary'),'光标':'pointer',
})} }}

{前缀}.iconButton:hover:not(:disabled){{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.iconButton:disabled{{ {样式({
    '光标':'default','不透明度':0.4,
})} }}

{前缀}.iconButtonDanger:hover:not(:disabled){{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover-danger'),
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.modelAdvanced{{ {样式({
    '显示':'grid','网格列模板':'repeat(2, minmax(0, 1fr))',
    '间距':f'8{像素}','内边距':f'8{像素} 4{像素} 2{像素}',
})} }}

{前缀}.modelField{{ {样式({
    '显示':'flex','弹性方向':'column','最小宽度':'0','间距':f'4{像素}',
})} }}

{前缀}.modelInputTypes{{ {样式({
    '网格列':'1 / -1','最小宽度':'0','外边距':0,'内边距':0,'边框':'none',
})} }}

{前缀}.modelInputTypes legend{{ {样式({
    '内边距':0,'下外边距':f'4{像素}',
})} }}

{前缀}.modelInputChoices{{ {样式({
    '显示':'flex','弹性换行':'wrap','间距':f'16{像素}',
    '最小高度':f'32{像素}','交叉轴对齐':'center',
})} }}

{前缀}.modelFieldLabel{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'12{像素}','行高':f'18{像素}',
})} }}

{前缀}.modelReasoning{{ {样式({
    '网格列':'1 / -1','显示':'flex','弹性方向':'column',
    '间距':f'6{像素}','最小宽度':'0',
})} }}

{前缀}.modelReasoningLabel{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'6{像素}',
})} }}

{前缀}.modelReasoningHead{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'space-between','间距':f'8{像素}',
})} }}

{前缀}.modelReasoningRow{{ {样式({
    '显示':'grid',
    '网格列模板':'minmax(0, 1fr) minmax(0, 1fr) auto',
    '交叉轴对齐':'center','间距':f'6{像素}',
})} }}

{前缀}.modelReasoningRow {前缀}.selectInput{{ {样式({
    '最大宽度':'none',
})} }}

{前缀}.modelReasoningValueInput{{ {样式({
    '字体族':变量('ds-font-family-code'),'字号':f'13{像素}',
})} }}

{前缀}.modelEmpty{{ {样式({
    '内边距':f'12{像素}',
    '边框':f'1{像素} dashed var(--dsw-alias-border-l3)',
    '边框圆角':变量('dsw-radius-lg'),'文本对齐':'center',
})} }}

{前缀}.addModelButton{{ {样式({
    '盒模型':'border-box','自身对齐':'flex-start',
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'4{像素}',
    '高度':f'28{像素}','内边距':f'0 10{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
    '边框圆角':变量('dsw-radius-sm'),'背景':'transparent',
    '颜色':变量('dsw-alias-label-primary'),
    '字体':'inherit','字号':f'12{像素}','行高':f'18{像素}','光标':'pointer',
})} }}

{前缀}.addModelButton:hover:not(:disabled){{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.input{{ {样式({
    '盒模型':'border-box','宽度':'100%','高度':f'32{像素}',
    '内边距':f'0 10{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':变量('dsw-radius-md'),
    '字体':'inherit','字号':f'14{像素}','行高':f'22{像素}',
    '背景':变量('dsw-alias-bg-layer-1'),
    '颜色':变量('dsw-alias-label-primary'),
})} }}

select{前缀}.input{{ {样式({
    '最大宽度':f'240{像素}','光标':'pointer',
})} }}

{前缀}.input:focus{{ {样式({
    '轮廓':'none','边框颜色':变量('dsw-alias-state-business-primary'),
})} }}

{前缀}.input::placeholder{{ {样式({
    '颜色':变量('dsw-alias-label-dimmed'),
})} }}

{前缀}.input:disabled{{ {样式({
    '不透明度':0.6,'光标':'default',
})} }}

{前缀}.keyInput{{ {样式({'定位':'relative'})} }}

{前缀}.keyInputFilled{{ {样式({'右内边距':f'40{像素}'})} }}

{前缀}.keyToggle{{ {样式({
    '定位':'absolute','内嵌':f'1{像素} 1{像素} 1{像素} auto',
    '显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'32{像素}','内边距':0,'边框':'none',
    '边框圆角':变量('dsw-radius-md'),'背景':'none',
    '颜色':变量('dsw-alias-label-secondary'),'光标':'pointer',
})} }}

{前缀}.keyToggle:hover:not(:disabled){{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.keyToggle:focus-visible{{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'-2{像素}',
})} }}

{前缀}.keyToggle:disabled{{ {样式({
    '不透明度':0.6,'光标':'default',
})} }}

{前缀}.selectInput{{ {样式({
    '外观':'none','右内边距':f'32{像素}',
    '背景图':"url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 12 12' fill='none'%3E%3Cpath d='M3 4.5L6 7.5L9 4.5' stroke='%2381858C' stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E\")",
    '背景重复':'no-repeat','背景位置':'right 12px center','背景尺寸':f'12{像素} 12{像素}',
})} }}

{前缀}.error{{ {样式({
    '外边距':0,'字号':f'12{像素}','行高':f'18{像素}',
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.deleteDialog{{ {样式({'宽度':'min(480px, 100%)'})} }}

[data-dsh-css="modal"].dialog.deleteDialog{{ {样式({'宽度':'min(480px, 100%)'})} }}

{前缀}.deleteConfirm:not(:disabled){{ {样式({
    '边框颜色':变量('dsw-alias-state-error-primary'),
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.deleteConfirm:hover:not(:disabled){{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover-danger'),
})} }}

{前缀}.hiddenLabel{{ {样式({
    '定位':'absolute','宽度':f'1{像素}','高度':f'1{像素}',
    '溢出':'hidden','裁剪':'rect(0 0 0 0)','空白':'nowrap',
})} }}

@media (prefers-reduced-motion: reduce){{
    {前缀}.customizedSummary::before,{前缀}.switchThumb{{ {样式({
        '过渡':'none',
    })} }}
}}

{前缀}.fetchDialog{{ {样式({
    '最大宽度':f'520{像素}',
    变量('dsh-scrollbar-thumb'):变量('dsw-alias-scrollbar-bg-l2'),
    变量('dsh-scrollbar-thumb-hover'):变量('dsw-alias-scrollbar-hover-l2'),
})} }}

[data-dsh-css="modal"].dialog.fetchDialog{{ {样式({
    '宽度':'min(520px, 100%)','最大宽度':f'520{像素}',
    变量('dsh-scrollbar-thumb'):变量('dsw-alias-scrollbar-bg-l2'),
    变量('dsh-scrollbar-thumb-hover'):变量('dsw-alias-scrollbar-hover-l2'),
})} }}

{前缀}.candidateToolbar{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}','下外边距':f'6{像素}',
})} }}

{前缀}.candidateSearch{{ {样式({
    '最小宽度':'0','弹性':'1 1 240px',
})} }}

{前缀}.candidateList{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'2{像素}',
    '最大高度':f'320{像素}','外边距':0,'垂直溢出':'auto','内边距':0,
    '列表样式':'none',
})} }}

{前缀}.candidate{{ {样式({
    '边框圆角':变量('dsw-radius-md'),
})} }}

{前缀}.candidateLabel{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
    '内边距':f'6{像素} 8{像素}','光标':'pointer',
})} }}

{前缀}.candidateId{{ {样式({
    '弹性':'1 1 auto','最小宽度':'0',
    '字体族':变量('ds-font-family-code'),'字号':f'13{像素}',
    '溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.candidateEmpty{{ {样式({
    '外边距':f'24{像素} 0','颜色':变量('dsw-alias-label-secondary'),
    '字号':f'13{像素}','行高':f'20{像素}','文本对齐':'center',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'模型分区样式',
}]
