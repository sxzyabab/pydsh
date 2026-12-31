'统计页签的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='stats'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root{{ {样式({
    '显示':'flex','弹性方向':'column','盒模型':'border-box',
    '宽度':'100%','高度':'100%','最小高度':0,
    '下内边距':'calc(var(--dsh-composer-height, 152px) + 8px)',
    '溢出':'hidden','颜色':变量('dsw-alias-label-primary'),
    '字体':变量('dsw-font-xxs-12'),
})} }}

{前缀}.scroll{{ {样式({
    '盒模型':'border-box','弹性':1,'高度':'100%','最小高度':0,
    '垂直溢出':'auto','内边距':f'0 20{像素} 16{像素}',
})} }}

{前缀}.scroll > :first-child{{ {样式({'上外边距':f'12{像素}'})} }}

{前缀}.empty{{ {样式({
    '内边距':f'24{像素} 0',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.table{{ {样式({
    '宽度':'100%','表格布局':'fixed','边框合并':'collapse',
    '边框间距':0,'字体':变量('dsw-font-xxs-12'),
    '数字变体':'tabular-nums',
})} }}

{前缀}.table col:nth-child(1){{ {样式({'宽度':'13%'})} }}
{前缀}.table col:nth-child(2){{ {样式({'宽度':'15%'})} }}
{前缀}.table col:nth-child(3){{ {样式({'宽度':'13.5%'})} }}
{前缀}.table col:nth-child(4){{ {样式({'宽度':'5.5%'})} }}
{前缀}.table col:nth-child(5){{ {样式({'宽度':'5.5%'})} }}
{前缀}.table col:nth-child(6){{ {样式({'宽度':'6.5%'})} }}
{前缀}.table col:nth-child(7){{ {样式({'宽度':'6%'})} }}
{前缀}.table col:nth-child(8){{ {样式({'宽度':'6%'})} }}
{前缀}.table col:nth-child(9){{ {样式({'宽度':'7.5%'})} }}
{前缀}.table col:nth-child(10){{ {样式({'宽度':'6%'})} }}
{前缀}.table col:nth-child(11){{ {样式({'宽度':'15.5%'})} }}

{前缀}.thLeft,{前缀}.th{{ {样式({
    '定位':'sticky','层叠顺序':2,'上':0,'盒模型':'border-box',
    '内边距':f'4{像素} 8{像素}',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '背景':变量('dsw-alias-bg-layer-1'),
    '背景裁剪':'padding-box',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字体':变量('dsw-font-xxs-12'),'字重':500,'行高':1.25,
    '垂直对齐':'bottom','空白':'normal',
})} }}

{前缀}.thLeft{{ {样式({'文本对齐':'left'})} }}

{前缀}.th{{ {样式({'文本对齐':'left'})} }}

{前缀}.turnRow{{ {样式({'光标':'pointer'})} }}

{前缀}.turnCell,{前缀}.turnMetric,{前缀}.turnDid,{前缀}.promptCellTurn{{ {样式({
    '溢出':'hidden','文本溢出':'ellipsis',
    '内边距':f'6{像素} 8{像素}',
    '上边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '空白':'nowrap',
})} }}

{前缀}.turnCell{{ {样式({
    '溢出':'hidden','字重':600,'空白':'normal',
})} }}

{前缀}.turnMetric{{ {样式({'字重':600,'文本对齐':'left'})} }}

{前缀}.turnDid{{ {样式({'空白':'nowrap'})} }}

{前缀}.stepCount{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),'字重':400,
})} }}

{前缀}.toggle{{ {样式({
    '下边框':f'0.5{像素} dotted var(--dsw-alias-border-l2)',
    '颜色':变量('dsw-alias-label-secondary'),
    '字体':变量('dsw-font-xxxs-11'),'字重':400,
})} }}

{前缀}.rowToggle{{ {样式({
    '内边距':0,'边框':0,'背景':'none','颜色':'inherit',
    '光标':'pointer','字体':'inherit','文本对齐':'left',
})} }}

{前缀}.rowToggle:focus-visible{{ {样式({
    '轮廓':f'1{像素} solid var(--dsw-alias-state-business-primary)',
    '轮廓偏移':f'2{像素}',
})} }}

{前缀}.older{{ {样式({
    '显示':'flex','主轴对齐':'center',
    '内边距':f'2{像素} 0 10{像素}',
})} }}

{前缀}.olderStatus{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
    '字体':变量('dsw-font-xxs-12'),
})} }}

{前缀}.turnClock{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),'字重':400,
})} }}

{前缀}.stepRowClickable{{ {样式({'光标':'pointer'})} }}

{前缀}.stepRowError{{ {样式({
    '背景':'color-mix(in srgb, var(--dsw-alias-state-error-primary) 8%, transparent)',
})} }}

{前缀}.stepCell{{ {样式({
    '盒模型':'border-box','高度':f'30{像素}',
    '内边距':f'0 8{像素} 0 22{像素}',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '盒阴影':f'inset 2{像素} 0 0 var(--dsw-alias-border-l1)',
    '颜色':变量('dsw-alias-label-secondary'),'空白':'nowrap',
})} }}

{前缀}.stepMetric,{前缀}.stepDid,{前缀}.promptCell{{ {样式({
    '溢出':'hidden','文本溢出':'ellipsis','盒模型':'border-box',
    '高度':f'30{像素}','内边距':f'0 8{像素}',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '空白':'nowrap',
})} }}

{前缀}.stepMetric{{ {样式({'文本对齐':'left'})} }}

{前缀}.compactionRow td,{前缀}.eventRow td{{ {样式({
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '背景':变量('dsw-alias-bg-layer-2'),
})} }}

{前缀}.compactionTag{{ {样式({
    '显示':'inline-block','右外边距':f'6{像素}',
    '内边距':f'0 4{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':f'4{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
    '字体':变量('dsw-font-xxxs-11'),
})} }}

{前缀}.rowTagWhen{{ {样式({
    '显示':'inline-flex','弹性换行':'wrap','交叉轴对齐':'center',
    '间距':f'2{像素} 6{像素}','最大宽度':'100%','垂直对齐':'middle',
})} }}

{前缀}.rowTagWhen .compactionTag{{ {样式({
    '最大宽度':'100%','右外边距':0,'行高':1.2,
    '溢出换行':'anywhere','空白':'normal',
})} }}

{前缀}.rowTagWhen .stepClock{{ {样式({
    '最大宽度':'100%','溢出换行':'anywhere',
})} }}

{前缀}.eventRow .stepCell,{前缀}.compactionRow .stepCell{{ {样式({
    '高度':'auto','最小高度':f'30{像素}',
    '上内边距':f'4{像素}','下内边距':f'4{像素}',
    '溢出':'hidden','空白':'normal',
})} }}

{前缀}.eventRow .rowTagWhen,{前缀}.compactionRow .rowTagWhen{{ {样式({
    '最大宽度':'100%',
})} }}

{前缀}.stepWhen{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'6{像素}',
    '最小高度':f'30{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
    '数字变体':'tabular-nums','垂直对齐':'middle',
})} }}

{前缀}.stepClock{{ {样式({'颜色':变量('dsw-alias-label-primary')})} }}

{前缀}.stepGap{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
    '字体':变量('dsw-font-xxxs-11'),
})} }}

{前缀}.stateRunning{{ {样式({
    '左外边距':f'6{像素}',
    '颜色':变量('dsw-alias-state-business-primary'),'字重':400,
})} }}

{前缀}.stateWarn{{ {样式({
    '左外边距':f'6{像素}',
    '颜色':变量('dsw-alias-state-warn-primary'),'字重':400,
})} }}

{前缀}.stateMuted{{ {样式({
    '左外边距':f'6{像素}',
    '颜色':变量('dsw-alias-label-secondary'),'字重':400,
})} }}

{前缀}.partialHint{{ {样式({
    '颜色':变量('dsw-alias-state-warn-primary'),
    '字体':变量('dsw-font-xxxs-11'),'字重':400,
})} }}

{前缀}.detailHint{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
    '字体':变量('dsw-font-xxxs-11'),'字重':400,
})} }}

{前缀}.promptText{{ {样式({
    '显示':'inline-block','最大宽度':f'260{像素}','溢出':'hidden',
    '颜色':变量('dsw-alias-label-primary'),'文本溢出':'ellipsis',
    '垂直对齐':'bottom','空白':'nowrap',
})} }}

{前缀}.promptClip{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'4{像素}','最小宽度':0,
})} }}

{前缀}.promptClip .promptText{{ {样式({
    '弹性':1,'最小宽度':0,'最大宽度':'none',
})} }}

{前缀}.triggerPill{{ {样式({
    '弹性':'none','最大宽度':'70%','溢出':'hidden',
    '文本溢出':'ellipsis','右外边距':f'4{像素}',
    '内边距':f'0 4{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':f'4{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
    '字体':变量('dsw-font-xxxs-11'),
})} }}

{前缀}.imagePill{{ {样式({
    '右外边距':0,'背景':'transparent','光标':'pointer',
})} }}

{前缀}.promptText + .imagePill{{ {样式({'左外边距':f'4{像素}'})} }}

{前缀}.imagePill[data-state='failed']{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

@media (hover: hover){{
    {前缀}.imagePill:hover{{ {样式({
        '背景':变量('dsw-alias-bg-layer-2'),
        '颜色':变量('dsw-alias-label-primary'),
    })} }}
}}

{前缀}.imagePill:focus-visible{{ {样式({
    '轮廓':f'1{像素} solid var(--dsw-alias-state-business-primary)',
    '轮廓偏移':f'1{像素}',
})} }}

{前缀}.imagePreview{{ {样式({
    '显示':'flex','弹性换行':'wrap','间距':f'6{像素}','最大宽度':f'284{像素}',
})} }}

{前缀}.imageThumb{{ {样式({
    '盒模型':'border-box','宽度':f'76{像素}','高度':f'76{像素}',
    '内边距':0,
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':f'4{像素}',
    '背景':变量('dsw-alias-bg-layer-2'),'光标':'pointer','溢出':'hidden',
})} }}

{前缀}.imageThumb img{{ {样式({
    '显示':'block','宽度':'100%','高度':'100%','对象适应':'cover',
})} }}

{前缀}.imagePreview[data-single='true'] .imageThumb{{ {样式({
    '宽度':'100%','高度':f'180{像素}',
})} }}

{前缀}.imagePreview[data-single='true'] .imageThumb img{{ {样式({
    '对象适应':'contain',
})} }}

{前缀}.imageThumb:focus-visible{{ {样式({
    '轮廓':f'1{像素} solid var(--dsw-alias-state-business-primary)',
    '轮廓偏移':f'1{像素}',
})} }}

@media (hover: hover){{
    {前缀}.imageThumb:hover{{ {样式({
        '边框颜色':变量('dsw-alias-state-business-primary'),
    })} }}
}}

{前缀}.imageThumbStatus{{ {样式({
    '盒模型':'border-box','显示':'inline-flex','弹性方向':'column',
    '交叉轴对齐':'center','主轴对齐':'center','间距':f'4{像素}',
    '宽度':f'76{像素}','最小高度':f'76{像素}','内边距':f'4{像素}',
    '边框':f'0.5{像素} dashed var(--dsw-alias-border-l2)',
    '边框圆角':f'4{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
    '字体':变量('dsw-font-xxxs-11'),'文本对齐':'center',
})} }}

{前缀}.imagePreview[data-single='true'] .imageThumbStatus{{ {样式({
    '宽度':'100%',
})} }}

{前缀}.imageThumbStatus[data-state='failed']{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.imageThumbStatus .chip{{ {样式({'右外边距':0})} }}

{前缀}.answerPreview{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),'字重':400,
})} }}

{前缀}.didClip{{ {样式({
    '显示':'inline-block','最大宽度':f'380{像素}','溢出':'hidden',
    '文本溢出':'ellipsis','垂直对齐':'bottom','空白':'nowrap',
})} }}

{前缀}.toolName{{ {样式({
    '颜色':'var(--stats-tool-color, var(--dsw-alias-label-secondary))',
    '字重':500,
})} }}

{前缀}.didHint{{ {样式({'颜色':变量('dsw-alias-label-secondary')})} }}

{前缀}.didSep{{ {样式({
    '外边距':f'0 4{像素}','颜色':变量('dsw-alias-label-caption'),
})} }}

{前缀}.didStat{{ {样式({'颜色':变量('dsw-alias-label-primary')})} }}

{前缀}.added{{ {样式({'颜色':变量('dsw-alias-state-success-primary')})} }}

{前缀}.removed{{ {样式({'颜色':变量('dsw-alias-state-error-primary')})} }}

{前缀}.countBadge{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','高度':f'19{像素}',
    '外边距':f'0 3{像素}','内边距':f'0 5{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':f'2{像素}','背景':变量('dsw-alias-bg-layer-2'),
    '颜色':变量('dsw-alias-label-primary'),'字号':f'10{像素}',
    '字重':650,'行高':f'14{像素}','垂直对齐':'bottom',
})} }}

{前缀}.failPill{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','高度':f'19{像素}',
    '右外边距':f'6{像素}','内边距':f'0 6{像素}',
    '边框圆角':f'2{像素}',
    '背景':变量('dsw-alias-state-error-primary'),
    '颜色':变量('dsw-alias-bg-base'),'字号':f'10{像素}',
    '字重':650,'行高':f'14{像素}','垂直对齐':'bottom',
})} }}

{前缀}.pills{{ {样式({
    '显示':'flex','弹性换行':'wrap','交叉轴对齐':'center',
    '间距':f'6{像素}','最大宽度':f'380{像素}',
})} }}

{前缀}.pill{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'5{像素}',
    '高度':f'19{像素}','内边距':f'0 6{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':f'2{像素}','背景':变量('dsw-alias-bg-layer-2'),
    '颜色':变量('dsw-alias-label-primary'),'字号':f'10{像素}','字重':650,
})} }}

{前缀}.pillMuted{{ {样式({'颜色':变量('dsw-alias-label-secondary')})} }}

{前缀}.dot{{ {样式({
    '显示':'inline-block','宽度':f'6{像素}','高度':f'6{像素}',
    '边框圆角':'50%','角形状':'round',
    '背景':'var(--stats-tool-color, var(--dsw-alias-label-secondary))',
})} }}

{前缀}.mix{{ {样式({
    '显示':'flex','高度':f'4{像素}','最大宽度':f'380{像素}',
    '上外边距':f'5{像素}','边框圆角':f'2{像素}',
    '背景':变量('dsw-alias-bg-layer-2'),'溢出':'hidden',
})} }}

{前缀}.mixSegment{{ {样式({
    '显示':'block',
    '背景':'var(--stats-tool-color, var(--dsw-alias-label-secondary))',
})} }}

{前缀}.tone0{{ {样式({变量('stats-tool-color'):变量('dsw-alias-state-business-primary')})} }}
{前缀}.tone1{{ {样式({变量('stats-tool-color'):变量('dsw-alias-state-success-primary')})} }}
{前缀}.tone2{{ {样式({变量('stats-tool-color'):变量('dsw-alias-state-warn-primary')})} }}
{前缀}.tone3{{ {样式({变量('stats-tool-color'):变量('dsw-alias-state-error-secondary')})} }}
{前缀}.tone4{{ {样式({变量('stats-tool-color'):变量('dsw-alias-brand-primary-new-colorprimary-new-color')})} }}
{前缀}.tone5{{ {样式({变量('stats-tool-color'):变量('dsw-alias-state-success-secondary')})} }}
{前缀}.tone6{{ {样式({变量('stats-tool-color'):变量('dsw-alias-state-warn-label')})} }}
{前缀}.tone7{{ {样式({变量('stats-tool-color'):变量('dsw-alias-label-caption')})} }}

{前缀}.num{{ {样式({
    '显示':'inline-block','最小宽度':f'62{像素}',
    '数字变体':'tabular-nums','文本对齐':'left',
})} }}

{前缀}.numDelta{{ {样式({
    '显示':'inline-block','最小宽度':f'62{像素}',
    '字体':变量('dsw-font-xxxs-11'),'数字变体':'tabular-nums',
    '文本对齐':'left',
})} }}

{前缀}.deltaUp{{ {样式({'颜色':变量('dsw-alias-state-success-primary')})} }}

{前缀}.deltaDown{{ {样式({'颜色':变量('dsw-alias-state-error-primary')})} }}

{前缀}.timeWrap{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}','宽度':'100%',
})} }}

{前缀}.barTurn{{ {样式({
    '显示':'inline-block','盒模型':'border-box','弹性':1,
    '最小宽度':f'40{像素}','高度':f'14{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':f'2{像素}','背景':变量('dsw-alias-bg-layer-2'),
    '溢出':'hidden','垂直对齐':'middle',
})} }}

{前缀}.barStep{{ {样式({
    '显示':'inline-block','弹性':1,'最小宽度':f'32{像素}',
    '高度':f'6{像素}','边框圆角':f'2{像素}',
    '背景':变量('dsw-alias-bg-layer-2'),'溢出':'hidden',
    '垂直对齐':'middle',
})} }}

{前缀}.barFill{{ {样式({'显示':'flex','高度':'100%'})} }}

{前缀}.barSegment{{ {样式({'显示':'block','高度':'100%'})} }}

{前缀}.barTtft{{ {样式({
    '背景':变量('dsw-alias-state-business-primary'),'不透明度':0.5,
})} }}

{前缀}.barDecode{{ {样式({'背景':变量('dsw-alias-state-business-primary')})} }}

{前缀}.barTool{{ {样式({'背景':变量('dsw-alias-state-warn-primary')})} }}

{前缀}.barRest{{ {样式({'背景':变量('dsw-alias-label-caption')})} }}

{前缀}.timeValue{{ {样式({
    '最小宽度':f'58{像素}','数字变体':'tabular-nums','文本对齐':'left',
})} }}

{前缀}.timeRunning{{ {样式({
    '最小宽度':f'58{像素}',
    '颜色':变量('dsw-alias-state-business-primary'),
    '数字变体':'tabular-nums','文本对齐':'left',
})} }}

{前缀}.moreCell{{ {样式({
    '内边距':f'2{像素} 8{像素} 8{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
    '字体':变量('dsw-font-xxxs-11'),'行高':1.9,'空白':'normal',
})} }}

{前缀}.moreText{{ {样式({'右外边距':f'10{像素}'})} }}

{前缀}.chip,{前缀}.chipOn{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'5{像素}',
    '高度':f'19{像素}','右外边距':f'8{像素}','内边距':f'0 6{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':f'2{像素}','背景':变量('dsw-alias-bg-layer-2'),
    '颜色':变量('dsw-alias-label-primary'),'光标':'pointer',
    '字号':f'10{像素}','字重':650,
})} }}

{前缀}.chipOn{{ {样式({
    '边框颜色':变量('dsw-alias-state-business-primary'),
})} }}

{前缀}.chip:focus-visible,{前缀}.chipOn:focus-visible{{ {样式({
    '轮廓':f'1{像素} solid var(--dsw-alias-state-business-primary)',
    '轮廓偏移':f'1{像素}',
})} }}

{前缀}.detailCell{{ {样式({
    '内边距':f'6{像素} 8{像素} 12{像素} 22{像素}',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '盒阴影':f'inset 2{像素} 0 0 var(--dsw-alias-border-l1)',
    '字体':变量('dsw-font-xs-13'),
})} }}

{前缀}.answerSection{{ {样式({'下外边距':f'10{像素}'})} }}

{前缀}.answerBody{{ {样式({
    '溢出':'auto','最大高度':f'420{像素}','内边距':f'8{像素}',
    '边框圆角':f'6{像素}','背景':变量('dsw-alias-bg-layer-2'),
    '颜色':变量('dsw-alias-label-primary'),'断词':'break-word',
})} }}

{前缀}.detailHead{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'6{像素}',
    '外边距':f'2{像素} 0 8{像素}',
})} }}

{前缀}.detailTitle{{ {样式({'字体':变量('dsw-font-xs-strong-13')})} }}

{前缀}.detailActions{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'6{像素}',
    '左外边距':'auto',
})} }}

{前缀}.block{{ {样式({
    '下外边距':f'10{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':f'6{像素}','溢出':'hidden',
})} }}

{前缀}.blockHead{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'6{像素}',
    '高度':f'26{像素}','内边距':f'0 8{像素}',
    '背景':变量('dsw-alias-bg-layer-2'),
    '字体':变量('dsw-font-xxs-12'),
})} }}

{前缀}.blockHint{{ {样式({
    '最小宽度':0,'溢出':'hidden',
    '颜色':变量('dsw-alias-label-secondary'),
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.blockMeta{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
    '字体':变量('dsw-font-xxxs-11'),'空白':'nowrap',
})} }}

{前缀}.blockSub{{ {样式({
    '内边距':f'4{像素} 8{像素} 0',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字体':变量('dsw-font-xxxs-11'),
})} }}

{前缀}.blockEmpty{{ {样式({
    '显示':'block','内边距':f'6{像素} 8{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
    '字体':变量('dsw-font-xxxs-11'),
})} }}

{前缀}.copy{{ {样式({
    '高度':f'18{像素}','左外边距':'auto','内边距':f'0 8{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':f'4{像素}','背景':'transparent',
    '颜色':变量('dsw-alias-label-secondary'),'光标':'pointer',
    '字体':变量('dsw-font-xxxs-11'),
})} }}

@media (hover: hover){{
    {前缀}.copy:hover{{ {样式({
        '颜色':变量('dsw-alias-label-primary'),
    })} }}
}}

{前缀}.copy:focus-visible{{ {样式({
    '轮廓':f'1{像素} solid var(--dsw-alias-state-business-primary)',
    '轮廓偏移':f'1{像素}',
})} }}

{前缀}.code{{ {样式({
    '盒模型':'border-box','外边距':0,'内边距':f'6{像素} 8{像素}',
    '最大高度':f'320{像素}','溢出':'auto',
    变量('dsh-scrollbar-thumb'):变量('dsw-alias-scrollbar-bg-l2'),
    变量('dsh-scrollbar-thumb-hover'):变量('dsw-alias-scrollbar-hover-l2'),
    '字体':f'12{像素}/18{像素} var(--ds-font-family-code)',
    '制表符尺寸':2,'空白':'pre',
})} }}

{前缀}.codeWrap{{ {样式({
    '空白':'pre-wrap','溢出换行':'anywhere',
})} }}

{前缀}.codeLine,{前缀}.diffAdd,{前缀}.diffDel{{ {样式({
    '显示':'block','空白':'pre',
})} }}

{前缀}.codeWrap .codeLine,{前缀}.codeWrap .diffAdd,{前缀}.codeWrap .diffDel{{ {样式({
    '空白':'pre-wrap','溢出换行':'anywhere',
})} }}

{前缀}.diffAdd{{ {样式({'颜色':变量('dsw-alias-state-success-primary')})} }}

{前缀}.diffDel{{ {样式({'颜色':变量('dsw-alias-state-error-primary')})} }}

{前缀}.toolbar{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
    '外边距':f'8{像素} 20{像素} 0','内边距':f'8{像素} 0',
    '上边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '字体':变量('dsw-font-xxs-12'),
})} }}

{前缀}.summary{{ {样式({
    '右外边距':'auto','弹性':'none','空白':'nowrap',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.controls{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
    '行间距':f'6{像素}','弹性换行':'wrap',
})} }}

{前缀}.controlLabel{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),'空白':'nowrap',
})} }}

{前缀}.contextMode{{ {样式({'弹性':'none'})} }}

{前缀}.totalsRow td{{ {样式({
    '上边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '背景':变量('dsw-alias-bg-layer-1'),'字重':600,
})} }}

{前缀}.totalsLabel{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),'字重':600,
})} }}

{前缀}.totalsMeta{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),'字重':400,
})} }}

{前缀}.button{{ {样式({
    '内边距':f'4{像素} 10{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '边框圆角':f'6{像素}','背景':变量('dsw-alias-bg-layer-2'),
    '颜色':变量('dsw-alias-label-primary'),'光标':'pointer',
    '字号':f'12{像素}',
})} }}

@media (hover: hover){{
    {前缀}.button:hover{{ {样式({
        '背景':变量('dsw-alias-interactive-bg-hover'),
    })} }}
}}

{前缀}.button:focus-visible{{ {样式({
    '轮廓':f'1{像素} solid var(--dsw-alias-state-business-primary)',
    '轮廓偏移':f'1{像素}',
})} }}

{前缀}.buttonOff{{ {样式({
    '内边距':f'4{像素} 10{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '边框圆角':f'6{像素}','背景':'transparent',
    '颜色':变量('dsw-alias-label-secondary'),'光标':'default',
    '字号':f'12{像素}',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'会话统计样式',
}]
