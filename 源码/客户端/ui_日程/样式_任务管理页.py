'任务管理页的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='task-manager-page'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.page{{ {样式({
    '显示':'flex','宽度':'100%','高度':'100%',
    '最小宽度':0,'最小高度':0,'溢出':'hidden',
    '颜色':变量('dsw-alias-label-primary'),
    '背景':变量('dsw-alias-bg-base'),
    '字号':f'14{像素}','行高':1.6,
})} }}

{前缀}.listPane{{ {样式({
    '显示':'flex','弹性':1,'弹性方向':'column',
    '最小宽度':0,'最小高度':0,
})} }}

{前缀}.pageScroll{{ {样式({
    '弹性':1,'最小高度':0,'溢出':'auto','滚动条槽':'stable',
    变量('dsh-scrollbar-width'):f'9{像素}',
    变量('dsh-scrollbar-thumb-border'):f'2{像素}',
})} }}

{前缀}.pageContent{{ {样式({
    '最大宽度':f'960{像素}','外边距':'0 auto',
    '内边距':f'0 clamp(24px, 4vw, 48px) 48{像素}',
})} }}

{前缀}.pageHeading{{ {样式({
    '显示':'flex','弹性换行':'wrap','交叉轴对齐':'center',
    '主轴对齐':'space-between','间距':f'16{像素}',
    '上内边距':f'28{像素}','下外边距':f'24{像素}',
})} }}

:global([data-platform='darwin']) {前缀}.pageHeading{{ {样式({
    '上内边距':'calc(28px + var(--dsh-frame-top-clearance, 0px))',
})} }}

{前缀}.pageHeading h1{{ {样式({
    '弹性':'0 1 auto','最小宽度':0,'最大宽度':'100%',
    '外边距':0,'字号':f'20{像素}','行高':f'28{像素}','字重':500,
})} }}

{前缀}.newButton{{ {样式({
    '高度':f'32{像素}','字号':f'13{像素}','行高':f'20{像素}',
    '内边距':f'0 12{像素}','边框圆角':f'16{像素}',
})} }}

{前缀}.filters,{前缀}.filterTabs{{ {样式({
    '显示':'flex','弹性换行':'wrap','交叉轴对齐':'center',
    '间距':f'8{像素} 12{像素}',
})} }}

{前缀}.filters{{ {样式({'下外边距':f'14{像素}'})} }}

{前缀}.filterTab{{ {样式({
    '显示':'inline-flex','弹性':'none','交叉轴对齐':'center',
    '高度':f'28{像素}','内边距':f'0 10{像素}','边框':0,
    '边框圆角':f'14{像素}','背景':'transparent',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字体':'inherit','字号':f'14{像素}','行高':f'22{像素}',
    '空白':'nowrap','光标':'pointer',
})} }}

{前缀}.filterTab:hover,{前缀}.filterTabActive{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.filterTabActive{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.searchField{{ {样式({
    '显示':'flex','交叉轴对齐':'center','高度':f'36{像素}',
    '外边距':f'0 0 16{像素}','内边距':f'0 10{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
    '边框圆角':f'12{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.searchField:focus-within{{ {样式({
    '边框颜色':变量('dsw-alias-state-business-primary'),
})} }}

{前缀}.searchField > :first-child{{ {样式({
    '弹性':1,'最小宽度':0,'高度':'100%',
    '内边距':0,'边框':0,'背景':'transparent',
})} }}

{前缀}.searchClear{{ {样式({
    '弹性':'none','宽度':f'28{像素}','高度':f'28{像素}',
    '右外边距':f'-6{像素}','内边距':0,
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.listRows{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'2{像素}',
    '外边距':0,'内边距':0,'列表样式':'none',
})} }}

{前缀}.row{{ {样式({
    '显示':'flex','交叉轴对齐':'flex-start','间距':f'12{像素}',
    '宽度':'100%','高度':'auto','内边距':f'8{像素}',
    '边框':0,'边框圆角':f'12{像素}','背景':'transparent',
    '颜色':'inherit','字体':'inherit','文本对齐':'left','光标':'pointer',
})} }}

{前缀}.row:hover,{前缀}.selectedRow{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.rowGlyph{{ {样式({
    '弹性':'none','宽度':f'16{像素}','高度':f'20{像素}',
    '上外边距':f'2{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.rowContent{{ {样式({
    '显示':'flex','弹性':1,'弹性方向':'column','最小宽度':0,
})} }}

{前缀}.rowTitle{{ {样式({
    '溢出':'hidden','字重':500,'行高':f'23{像素}',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.rowSummary{{ {样式({
    '显示':'block','上外边距':f'2{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'13{像素}','行高':f'21{像素}','溢出换行':'anywhere',
})} }}

{前缀}.metadata{{ {样式({
    '颜色':'inherit','字号':f'13{像素}','行高':f'21{像素}',
})} }}

{前缀}.metadata + .metadata::before{{ {样式({
    '内容':"' · '",'内边距':f'0 2{像素}',
})} }}

{前缀}.endedRow .rowTitle,{前缀}.endedRow .rowSummary{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.notice{{ {样式({
    '显示':'flex','交叉轴对齐':'flex-start','弹性换行':'wrap',
    '间距':f'9{像素}','外边距':f'0 0 20{像素}',
    '内边距':f'12{像素} 14{像素}','边框圆角':f'10{像素}',
    '背景':变量('dsw-specific-sidebar-fill'),
    '颜色':变量('dsw-alias-label-secondary'),
    '字号':f'12{像素}','行高':f'20{像素}',
})} }}

{前缀}.notice p{{ {样式({'弹性':1,'外边距':0})} }}

{前缀}.empty{{ {样式({
    '显示':'flex','交叉轴对齐':'center','弹性方向':'column',
    '内边距':f'48{像素} 20{像素}','文本对齐':'center',
    '颜色':变量('dsw-alias-label-tertiary'),'字号':f'14{像素}',
})} }}

{前缀}.empty h2,{前缀}.empty h3,{前缀}.empty .emptyTitle,{前缀}.empty p{{ {样式({
    '外边距':0,'颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'14{像素}','字重':400,
})} }}

{前缀}.emptyGlyph{{ {样式({
    '下外边距':f'12{像素}',
    '颜色':变量('dsw-alias-label-caption'),
})} }}

{前缀}.emptyAction{{ {样式({'上外边距':f'16{像素}'})} }}

{前缀}.detail{{ {样式({
    变量('detail-gutter'):f'24{像素}',
    '定位':'relative','显示':'flex','弹性':'0 0 47%',
    '弹性方向':'column','最小宽度':0,'最小高度':0,
    '左边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '背景':变量('dsw-alias-bg-base'),
})} }}

{前缀}.detail:focus-visible{{ {样式({'轮廓':'none'})} }}

{前缀}.tabBody{{ {样式({
    '显示':'flex','弹性':'1 1 auto','弹性方向':'column',
    '高度':'100%','最小宽度':0,'最小高度':0,
})} }}

{前缀}.tabBody > .detail{{ {样式({
    '弹性':'1 1 auto','左边框':0,
})} }}

{前缀}.tabBody > .empty{{ {样式({
    '弹性':'1 1 auto','主轴对齐':'center',
})} }}

{前缀}.tabTitleIcon{{ {样式({
    '弹性':'none','颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.detailTabsBar{{ {样式({
    '显示':'flex','弹性收缩':0,'交叉轴对齐':'center',
    '主轴对齐':'space-between','间距':f'20{像素}',
    '高度':f'44{像素}','最小高度':f'44{像素}',
    '内边距':'0 var(--detail-gutter)',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
})} }}

{前缀}.detailTabs{{ {样式({
    '显示':'flex','弹性':'1 1 auto','自身交叉轴对齐':'flex-end',
    '间距':f'36{像素}','最小宽度':0,'水平溢出':'auto',
    '滚动条宽度':'none',
})} }}

{前缀}.detailActions{{ {样式({
    '显示':'flex','弹性':'none','交叉轴对齐':'center',
    '间距':f'8{像素}','右外边距':f'-8{像素}',
})} }}

{前缀}.detailIconButton{{ {样式({
    '弹性':'none','宽度':f'28{像素}','高度':f'28{像素}',
    '内边距':0,'颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.detailTab{{ {样式({
    '弹性':'none','定位':'relative',
    '内边距':f'0 0 13{像素}','边框':'none','背景':'transparent',
    '字号':f'13{像素}','行高':f'16{像素}','字重':500,
    '颜色':变量('dsw-alias-label-tertiary'),'光标':'pointer',
})} }}

{前缀}.detailTab[aria-selected="true"]{{ {样式({
    '颜色':变量('dsw-alias-state-business-primary'),
})} }}

{前缀}.detailTab[aria-selected="true"]::after{{ {样式({
    '内容':"''",'定位':'absolute','右':0,'下':f'-1{像素}','左':0,
    '高度':f'2{像素}','边框圆角':f'2{像素}',
    '背景':变量('dsw-alias-state-business-primary'),
})} }}

{前缀}.detailScroll{{ {样式({
    '弹性':1,'最小高度':0,'溢出':'auto',
    '内边距':f'24{像素} var(--detail-gutter) 28{像素}',
})} }}

{前缀}.detailHeader{{ {样式({
    '显示':'flex','下外边距':f'4{像素}',
})} }}

{前缀}.editName,{前缀}.readonlyName{{ {样式({
    '弹性':1,'宽度':'100%','最小宽度':0,'外边距':0,'内边距':0,
    '边框':0,'轮廓':0,'背景':'transparent',
    '颜色':变量('dsw-alias-label-primary'),
    '字号':f'20{像素}','行高':f'28{像素}','字重':500,
})} }}

{前缀}.editName:focus{{ {样式({
    '盒阴影':'0 1px var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
})} }}

{前缀}.nextRun{{ {样式({
    '显示':'flex','交叉轴对齐':'center','最小高度':f'20{像素}',
    '下外边距':f'20{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'13{像素}','行高':f'20{像素}',
})} }}

{前缀}.nextRun p{{ {样式({'外边距':0})} }}

{前缀}.nextRunRelative{{ {样式({'颜色':'inherit'})} }}

{前缀}.instruction,{前缀}.readonlyPrompt{{ {样式({
    '盒模型':'border-box','宽度':'100%','外边距':0,
    '字号':f'14{像素}','行高':f'24{像素}',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.instruction{{ {样式({
    '最小高度':f'112{像素}','最大高度':f'160{像素}',
    '内边距':f'12{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
    '边框圆角':f'16{像素}',
    '背景':变量('dsw-alias-bg-base'),'调整大小':'none',
})} }}

{前缀}.instruction:focus{{ {样式({
    '边框颜色':变量('dsw-alias-state-business-primary'),'轮廓':'none',
})} }}

{前缀}.readonlyPrompt{{ {样式({
    '空白':'pre-wrap','溢出换行':'anywhere',
})} }}

{前缀}.ruleCard{{ {样式({'上外边距':f'28{像素}'})} }}

{前缀}.ruleCard h3{{ {样式({
    '外边距':f'0 0 8{像素} 10{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'13{像素}','行高':f'20{像素}','字重':400,
})} }}

{前缀}.ruleRow,{前缀}.ruleValue{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'space-between',
    '间距':f'12{像素}','宽度':'100%','最小高度':f'48{像素}',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
})} }}

{前缀}.ruleValue{{ {样式({
    '内边距':0,'左边框':0,'右边框':0,'上边框':0,
    '背景':'transparent','颜色':变量('dsw-alias-label-primary'),
    '字体':'inherit','文本对齐':'left','光标':'pointer',
})} }}

{前缀}.ruleLabel{{ {样式({
    '弹性':'none','颜色':变量('dsw-alias-label-primary'),
    '字号':f'14{像素}',
})} }}

{前缀}.ruleCurrent{{ {样式({
    '最小宽度':0,'溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.ruleInput,{前缀}.pickerTrigger{{ {样式({
    '边框':0,'背景':'transparent',
    '颜色':变量('dsw-alias-label-primary'),
    '字体':'inherit','文本对齐':'right',
})} }}

{前缀}.pickerTrigger{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'6{像素}',
    '光标':'pointer',
})} }}

{前缀}.pickerIcon{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.ruleWeekdays,{前缀}.ruleMonthDays{{ {样式({
    '显示':'flex','弹性换行':'wrap','主轴对齐':'flex-end',
    '间距':f'4{像素}','内边距':f'6{像素} 0',
})} }}

{前缀}.ruleHint{{ {样式({
    '外边距':f'8{像素} 0 0 10{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),'字号':f'13{像素}',
})} }}

{前缀}.ruleHintError{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.ruleIntervalUnit{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.zoneSearch{{ {样式({
    '盒模型':'border-box','宽度':'100%',
    '内边距':f'6{像素} 8{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':f'7{像素}',
    '背景':变量('dsw-alias-bg-base'),
    '颜色':变量('dsw-alias-label-primary'),'字体':'inherit',
})} }}

{前缀}.zoneMenu.zoneMenu{{ {样式({
    '最大高度':'min(420px, calc(100dvh - 48px))',
})} }}

{前缀}.menuGuard{{ {样式({'显示':'contents'})} }}

{前缀}.deliveryHistory,{前缀}.recordsPanel:not([hidden]){{ {样式({
    '显示':'flex','弹性':1,'弹性方向':'column','最小高度':0,
})} }}

{前缀}.delivery{{ {样式({
    '显示':'flex','交叉轴对齐':'flex-start','间距':f'12{像素}',
    '内边距':f'14{像素} 8{像素}',
    '字号':f'14{像素}','行高':f'22{像素}',
})} }}

{前缀}.deliveryTime{{ {样式({'字重':500})} }}

{前缀}.savedPrompt{{ {样式({
    '外边距':f'6{像素} 0 0',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'13{像素}','行高':f'22{像素}','空白':'pre-wrap',
})} }}

{前缀}.retentionEnd{{ {样式({
    '内边距':f'0 var(--detail-gutter) 16{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),'字号':f'12{像素}',
})} }}

{前缀}.retentionLine{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'6{像素}',
})} }}

{前缀}.retentionInfo{{ {样式({
    '宽度':f'24{像素}','高度':f'24{像素}','边框':0,'背景':'transparent',
    '颜色':变量('dsw-alias-label-tertiary'),'光标':'pointer',
})} }}

{前缀}.retentionRule{{ {样式({
    '上外边距':f'12{像素}','内边距':f'12{像素} 14{像素}',
    '边框圆角':f'8{像素}','背景':变量('dsw-alias-bg-layer-1'),
})} }}

{前缀}.saveFooter,{前缀}.confirmActions{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'flex-end',
    '间距':f'8{像素}',
})} }}

{前缀}.saveFooter{{ {样式({
    '弹性收缩':0,'内边距':f'20{像素} var(--detail-gutter)',
    '上边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '背景':变量('dsw-alias-bg-base'),
})} }}

{前缀}.saveNotice,{前缀}.detailNotice{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),'字号':f'12{像素}',
})} }}

{前缀}.saveNotice{{ {样式({'右外边距':'auto'})} }}

{前缀}.detailNotice{{ {样式({
    '外边距':0,'内边距':f'0 var(--detail-gutter) 6{像素}',
})} }}

{前缀}.linkedSession{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'6{像素}',
    '高度':f'28{像素}','内边距':f'0 8{像素}',
    '边框':0,'边框圆角':f'14{像素}','背景':'transparent',
    '颜色':'inherit','光标':'pointer',
})} }}

{前缀}.linkedSessionLabel{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),'字号':f'13{像素}',
})} }}

{前缀}.linkedSessionName{{ {样式({
    '定位':'absolute','宽度':f'1{像素}','高度':f'1{像素}',
    '溢出':'hidden','裁剪':'rect(0 0 0 0)','空白':'nowrap',
})} }}

{前缀}.confirmTitle{{ {样式({
    '外边距':0,'溢出换行':'anywhere',
})} }}

{前缀}.deleteButton{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.saveFailure{{ {样式({
    '外边距':0,'内边距':f'12{像素} var(--detail-gutter) 0',
    '颜色':变量('dsw-alias-state-error-primary'),'字号':f'12{像素}',
})} }}

@media (max-width: 1100px){{
    {前缀}.detail{{ {样式({
        变量('detail-gutter'):f'20{像素}',
    })} }}
}}

@media (max-width: 760px){{
    {前缀}.hasDetails .listPane{{ {样式({'显示':'none'})} }}

    {前缀}.detail{{ {样式({
        '弹性基准':'100%','左边框':0,
    })} }}
}}

@media (max-width: 400px){{
    {前缀}.detail{{ {样式({
        变量('detail-gutter'):f'16{像素}',
    })} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'日程任务管理页样式',
}]
