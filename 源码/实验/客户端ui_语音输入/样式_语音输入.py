'语音输入的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='VoiceInput'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.trigger{{ {样式({
    '宽度':f'28{像素}','内边距':0,'弹性':'none',
})} }}

{前缀}.triggerAnchor{{ {样式({
    '显示':'inline-flex','弹性':'none',
})} }}

{前缀}.captureRow{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'12{像素}',
    '宽度':'100%','最小宽度':0,'最小高度':f'34{像素}',
})} }}

{前缀}.roundButton{{ {样式({
    '宽度':f'32{像素}','高度':f'32{像素}','内边距':0,
    '边框圆角':'50%','角形状':'round','弹性':'none',
    '背景':变量('dsw-specific-selector'),
})} }}

{前缀}.roundButton:hover:not(:disabled){{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover-solid'),
})} }}

{前缀}.waveform{{ {样式({
    '显示':'block','弹性':1,'宽度':0,'高度':f'24{像素}',
    '最小宽度':f'24{像素}','颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.activityMessage{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
    '弹性':1,'最小宽度':0,'字号':f'12{像素}',
    '颜色':变量('dsw-alias-label-secondary'),'溢出':'hidden','空白':'nowrap',
    '文本溢出':'ellipsis',
})} }}

{前缀}.inlineAction{{ {样式({
    '弹性':'none',
})} }}

{前缀}.preparation{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'10{像素}',
    '内边距':f'14{像素}','外边距':f'12{像素} 0',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '边框圆角':f'10{像素}','字号':f'13{像素}',
})} }}

{前缀}.preparation p{{ {样式({
    '外边距':0,
})} }}

{前缀}.preparationActions{{ {样式({
    '显示':'flex','间距':f'8{像素}',
})} }}

{前缀}.preparationActions:empty{{ {样式({
    '显示':'none',
})} }}

{前缀}.preparationError{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
    '溢出换行':'anywhere','字号':f'12{像素}',
})} }}

{前缀}.downloadFailure{{ {样式({
    '显示':'grid','间距':f'6{像素}','溢出换行':'anywhere',
})} }}

{前缀}.summaryRow{{ {样式({
    '最小高度':f'28{像素}','高度':'auto','弹性换行':'wrap','间距':f'4{像素}',
})} }}

{前缀}.summaryTitle{{ {样式({
    '弹性':1,'最小宽度':0,
})} }}

{前缀}.metric{{ {样式({
    '字号':f'12{像素}','颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.progress{{ {样式({
    '宽度':'100%','高度':f'6{像素}',
    '强调色':变量('dsw-alias-state-business-primary'),
})} }}

{前缀}.steps{{ {样式({
    '列表样式':'none','显示':'flex','弹性方向':'column','间距':f'14{像素}',
    '内边距':f'16{像素} 0 2{像素}','外边距':0,
})} }}

{前缀}.steps li{{ {样式({
    '显示':'flex','交叉轴对齐':'flex-start','间距':f'10{像素}',
    '行高':f'18{像素}',
})} }}

{前缀}.steps li > :first-child{{ {样式({
    '上外边距':f'1{像素}',
})} }}

{前缀}.steps li[data-step-state='pending']{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.stepBody{{ {样式({
    '弹性':1,'最小宽度':0,
})} }}

{前缀}.stepProgress{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'6{像素}','上外边距':f'6{像素}',
})} }}

{前缀}.stepProgress small{{ {样式({
    '字号':f'11{像素}','颜色':变量('dsw-alias-label-tertiary'),
    '溢出换行':'anywhere',
})} }}

{前缀}.preferences{{ {样式({
    '显示':'grid','间距':f'12{像素}','字号':f'13{像素}',
    '外边距':f'18{像素} 0',
})} }}

{前缀}.deviceRow,{前缀}.preferences label,{前缀}.sourceChoice label{{ {样式({
    '显示':'grid','网格列模板':'100px minmax(120px, 280px)',
    '交叉轴对齐':'center','间距':f'12{像素}',
})} }}

{前缀}.preferences select,{前缀}.sourceChoice select{{ {样式({
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '边框圆角':f'6{像素}','内边距':f'6{像素} 10{像素}',
    '背景':'transparent','颜色':'inherit','字体':'inherit',
})} }}

{前缀}.sourceChoice{{ {样式({
    '显示':'grid','间距':f'6{像素}',
})} }}

{前缀}.preferences p{{ {样式({
    '外边距':0,
})} }}

{前缀}.settingsCard{{ {样式({
    '列表样式':'none','内边距':f'16{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '边框圆角':f'10{像素}',
})} }}

{前缀}.settingsCard > p{{ {样式({
    '字号':f'13{像素}','颜色':变量('dsw-alias-label-secondary'),
    '外边距':f'8{像素} 0 0',
})} }}

{前缀}.setupEstimate{{ {样式({
    '显示':'grid','间距':f'10{像素}','内边距':f'12{像素}',
    '边框圆角':f'8{像素}',
    '背景':变量('dsw-alias-interactive-bg-hover'),
    '颜色':变量('dsw-alias-label-secondary'),'行高':1.6,
})} }}

{前缀}.setupEstimate dl{{ {样式({
    '显示':'grid','间距':f'6{像素}','外边距':0,
})} }}

{前缀}.setupEstimate dl > div{{ {样式({
    '显示':'grid','网格列模板':'72px minmax(0, 1fr)','间距':f'10{像素}',
})} }}

{前缀}.setupEstimate dt{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.setupEstimate dd{{ {样式({
    '外边距':0,
})} }}

{前缀}.setupEstimate small{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),'字号':f'12{像素}',
})} }}

{前缀}.deviceField{{ {样式({
    '定位':'relative','显示':'block','最小宽度':0,
})} }}

{前缀}.deviceField select{{ {样式({
    '宽度':'100%',
})} }}

{前缀}.deviceField select.deviceSelectMeter{{ {样式({
    '右内边距':f'72{像素}',
})} }}

{前缀}.deviceMeter{{ {样式({
    '定位':'absolute','上':'50%','右':f'24{像素}',
    '显示':'inline-flex','变换':'translateY(-50%)','指针事件':'none',
})} }}

{前缀}.deviceError{{ {样式({
    '网格列':2,'最小宽度':0,
    '颜色':变量('dsw-alias-state-error-primary'),
    '溢出换行':'anywhere','字号':f'12{像素}',
})} }}

{前缀}.inputLevel{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'3{像素}','弹性':'none',
})} }}

{前缀}.inputLevel > span{{ {样式({
    '宽度':f'3{像素}','高度':f'12{像素}','边框圆角':f'1{像素}',
    '背景':变量('dsw-alias-border-l1'),
})} }}

{前缀}.inputLevel > span[data-active='true']{{ {样式({
    '背景':变量('dsw-alias-state-success-primary'),
})} }}

@media (max-width: 480px){{
    {前缀}.deviceRow,{前缀}.preferences label,{前缀}.sourceChoice label{{ {样式({
        '网格列模板':'minmax(0, 1fr)','间距':f'6{像素}',
    })} }}

    {前缀}.deviceError{{ {样式({'网格列':1})} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'语音输入样式',
}]
