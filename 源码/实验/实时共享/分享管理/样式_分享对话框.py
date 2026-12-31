'分享对话框的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='ShareDialog'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.modal{{ {样式({
    '宽度':'min(520px, 100%)','最大高度':'100%',
})} }}

{前缀}.form{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'14{像素}',
    '宽度':'100%','最小高度':0,'最大高度':'100%','垂直溢出':'auto',
    变量('dsh-scrollbar-thumb'):变量('dsw-alias-scrollbar-bg-l2'),
    变量('dsh-scrollbar-thumb-hover'):变量('dsw-alias-scrollbar-hover-l2'),
})} }}

{前缀}.panel{{ {样式({
    '显示':'flex','弹性方向':'column','宽度':'100%',
    '最小高度':0,'最大高度':'100%',
})} }}

{前缀}.sessionTitle{{ {样式({
    '最大宽度':f'280{像素}','溢出':'hidden','文本溢出':'ellipsis',
    '空白':'nowrap','颜色':变量('dsw-alias-label-secondary'),
    '字号':f'12{像素}',
})} }}

{前缀}.panelHeader{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'6{像素}',
    '内边距':'14px 16px 10px',
})} }}

{前缀}.panelTitleBlock{{ {样式({
    '显示':'flex','弹性方向':'column','最小宽度':0,
})} }}

{前缀}.panelTitle{{ {样式({
    '外边距':0,'字号':f'15{像素}','字重':600,
})} }}

{前缀}.headerGap{{ {样式({'弹性':1})} }}

{前缀}.iconAction,{前缀}.textAction{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '内边距':f'4{像素}','边框':0,'边框圆角':f'6{像素}',
    '背景':'none','颜色':变量('dsw-alias-label-secondary'),
    '字体':'inherit','字号':f'12{像素}','光标':'pointer',
})} }}

@media (hover: hover){{
    {前缀}.iconAction:hover,{前缀}.textAction:hover{{ {样式({
        '背景':变量('dsw-alias-bg-layer-2'),
        '颜色':变量('dsw-alias-label-primary'),
    })} }}
}}

{前缀}.body{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'12{像素}',
    '内边距':'0 16px 4px','垂直溢出':'auto',
    变量('dsh-scrollbar-thumb'):变量('dsw-alias-scrollbar-bg-l2'),
    变量('dsh-scrollbar-thumb-hover'):变量('dsw-alias-scrollbar-hover-l2'),
})} }}

{前缀}.panelFooter{{ {样式({
    '显示':'flex','主轴对齐':'flex-end','间距':f'8{像素}',
    '内边距':'12px 16px 16px',
})} }}

{前缀}.row{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'space-between',
    '间距':f'12{像素}','字号':f'13{像素}',
})} }}

{前缀}.rowLabel{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
    '弹性收缩':0,'空白':'nowrap',
})} }}

{前缀}.hint{{ {样式({
    '外边距':0,'颜色':变量('dsw-alias-label-secondary'),'字号':f'12{像素}',
})} }}

{前缀}.identityName{{ {样式({'颜色':变量('dsw-alias-label-primary')})} }}

{前缀}.description{{ {样式({
    '外边距':0,'颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.diagnostics{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'6{像素}',
    '颜色':变量('dsw-alias-label-secondary'),'字号':f'12{像素}',
})} }}

{前缀}.diagnostics summary,{前缀}.outgoing summary{{ {样式({'光标':'pointer'})} }}

{前缀}.field{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'6{像素}',
})} }}

{前缀}.accountRow{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'6{像素}','最小高度':f'24{像素}',
})} }}

{前缀}.identityAvatar{{ {样式({
    '宽度':f'20{像素}','高度':f'20{像素}','边框圆角':'50%',
    '角形状':'round','对象适应':'cover',
})} }}

{前缀}.relayInput{{ {样式({'弹性':1,'最小宽度':0})} }}

{前缀}.relayInput input{{ {样式({'字体族':变量('ds-font-family-code')})} }}

{前缀}.label{{ {样式({
    '字号':f'12{像素}','颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.capabilities{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'8{像素}',
    '外边距':0,'内边距':'8px 10px 10px',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':f'8{像素}',
})} }}

{前缀}.capabilities legend{{ {样式({'内边距':f'0 4{像素}'})} }}

{前缀}.linkRow{{ {样式({
    '显示':'flex','间距':f'8{像素}','交叉轴对齐':'center',
})} }}

{前缀}.link{{ {样式({
    '最小宽度':0,'弹性':1,'颜色':变量('dsw-alias-brand-primary'),
    '溢出换行':'anywhere',
})} }}

{前缀}.error{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),'字号':f'12{像素}',
})} }}

{前缀}.testing{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),'字号':f'12{像素}',
})} }}

{前缀}.testOk{{ {样式({
    '颜色':变量('dsw-static-green-500'),'字号':f'12{像素}',
})} }}

{前缀}.testWarn{{ {样式({
    '颜色':变量('dsw-static-amber-500'),'字号':f'12{像素}',
})} }}

{前缀}.testFail{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),'字号':f'12{像素}',
})} }}

{前缀}.requests{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'8{像素}',
    '上内边距':f'12{像素}',
    '上边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
})} }}

{前缀}.outgoing{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'8{像素}',
    '上内边距':f'12{像素}',
    '上边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
})} }}

{前缀}.noRequests{{ {样式({
    '外边距':0,'颜色':变量('dsw-alias-label-secondary'),'字号':f'12{像素}',
})} }}

{前缀}.outgoingList{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'8{像素}',
    '外边距':0,'内边距':0,'列表样式':'none',
})} }}

{前缀}.outgoingItem{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'4{像素}',
    '内边距':f'10{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':f'8{像素}','字号':f'12{像素}',
})} }}

{前缀}.outgoingTop{{ {样式({
    '显示':'flex','主轴对齐':'space-between','间距':f'8{像素}','最小宽度':0,
})} }}

{前缀}.managerRow{{ {样式({
    '显示':'grid','网格列模板':'minmax(0, 1fr) 80px auto',
    '交叉轴对齐':'center','间距':f'8{像素}','最小宽度':0,
})} }}

{前缀}.managerRow strong{{ {样式({
    '最小宽度':0,'溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.managerRow > :last-child{{ {样式({'自身主轴对齐':'end'})} }}

{前缀}.managerActions{{ {样式({
    '显示':'flex','间距':f'4{像素}','自身主轴对齐':'end',
})} }}

{前缀}.outgoingTop strong{{ {样式({
    '最小宽度':0,'溢出换行':'anywhere',
})} }}

{前缀}.outgoingToggle{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'6{像素}','光标':'pointer',
})} }}

{前缀}.online,{前缀}.offline{{ {样式({
    '弹性':'none','颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.online::before,{前缀}.offline::before{{ {样式({
    '显示':'inline-block','宽度':f'6{像素}','高度':f'6{像素}',
    '右外边距':f'5{像素}','边框圆角':'50%','角形状':'round',
    '背景':变量('dsw-alias-label-tertiary'),'内容':"''",
})} }}

{前缀}.online::before{{ {样式({'背景':变量('dsw-static-green-500')})} }}

{前缀}.outgoingLink{{ {样式({
    '颜色':变量('dsw-alias-brand-primary'),'溢出换行':'anywhere',
})} }}

{前缀}.outgoingItem time{{ {样式({'颜色':变量('dsw-alias-label-tertiary')})} }}

{前缀}.outgoingActions{{ {样式({
    '显示':'flex','弹性换行':'wrap','间距':f'6{像素}','上外边距':f'4{像素}',
})} }}

{前缀}.subjectRow{{ {样式({
    '显示':'flex','间距':f'8{像素}','交叉轴对齐':'center',
})} }}

{前缀}.subjectList{{ {样式({
    '显示':'flex','弹性换行':'wrap','间距':f'6{像素}',
})} }}

{前缀}.subjectChip{{ {样式({
    '高度':f'24{像素}','内边距':f'0 10{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':f'12{像素}','角形状':'round',
    '背景':变量('dsw-alias-bg-layer-2'),
    '颜色':变量('dsw-alias-label-primary'),
    '字体':'inherit','字号':f'12{像素}','光标':'pointer',
})} }}

{前缀}.requestList{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'8{像素}',
    '外边距':0,'内边距':0,'列表样式':'none',
})} }}

{前缀}.requestItem{{ {样式({
    '显示':'grid','网格列模板':'1fr auto','间距':'2px 12px',
    '内边距':'8px 10px',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':f'8{像素}','字号':f'12{像素}',
})} }}

{前缀}.requestItem time{{ {样式({
    '网格列':'1 / -1','颜色':变量('dsw-alias-label-tertiary'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'分享对话框样式',
}]
