'会话根的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='conversation-root'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root{{ {样式({
    '显示':'flex','弹性方向':'column','高度':'100%','最小宽度':0,
    '容器类型':'inline-size',
    '背景':变量('dsw-alias-bg-base'),
    变量('dsh-chat-content-width'):f'748{像素}',
    变量('dsh-composer-card-max-width'):'calc(var(--dsh-chat-content-width) + 32px)',
    变量('dsh-composer-side-clearance'):f'16{像素}',
    变量('dsh-composer-dock-inset'):f'8{像素}',
})} }}

{前缀}.header{{ {样式({
    '定位':'relative','弹性':'none',
    '内边距':f'12{像素} 28{像素} 0 20{像素}',
    '下边框':f'1{像素} solid transparent',
})} }}

{前缀}.header::after{{ {样式({
    '内容':"''",'定位':'absolute','右':0,'下':f'1{像素}','左':0,
    '层叠顺序':0,'高度':f'1{像素}',
    '背景':变量('dsw-alias-border-l2'),'指针事件':'none',
})} }}

{前缀}.headerHidden{{ {样式({'显示':'none'})} }}

{前缀}.titleRow{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':0,'最小高度':f'32{像素}',
})} }}

{前缀}.titleCluster{{ {样式({
    '显示':'flex','弹性':1,'交叉轴对齐':'center','间距':f'10{像素}','最小宽度':0,
})} }}

{前缀}.crumbs{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'4{像素}',
    '最小宽度':0,'溢出':'hidden','空白':'nowrap',
})} }}

{前缀}.crumbSeg{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'4{像素}','最小宽度':0,
})} }}

{前缀}.crumbSep{{ {样式({
    '颜色':变量('dsw-alias-label-caption'),
    '字号':f'14{像素}','行高':f'20{像素}',
})} }}

{前缀}.crumb{{ {样式({
    '最大宽度':f'220{像素}','溢出':'hidden','内边距':f'4{像素} 8{像素}',
    '边框':'none','边框圆角':f'12{像素}','背景':'transparent',
    '字号':f'14{像素}','行高':f'20{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
    '文本溢出':'ellipsis','空白':'nowrap','光标':'pointer',
})} }}

{前缀}.crumb:hover:not(:disabled){{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.crumbCurrent{{ {样式({
    '字重':500,'颜色':变量('dsw-alias-label-primary'),'光标':'default',
})} }}

{前缀}.headerActions{{ {样式({
    '显示':'flex','弹性':'none','交叉轴对齐':'center','间距':f'8{像素}',
})} }}

{前缀}.headerUtilities{{ {样式({
    '显示':'flex','弹性':'none','交叉轴对齐':'center','间距':f'8{像素}',
    '左外边距':f'20{像素}',
})} }}

{前缀}.headerUtilities:empty{{ {样式({'显示':'none'})} }}

{前缀}.tabs{{ {样式({
    '定位':'relative','层叠顺序':1,'显示':'flex','间距':f'36{像素}',
    '上外边距':f'4{像素}','左内边距':f'8{像素}',
})} }}

{前缀}.tab{{ {样式({
    '定位':'relative','内边距':f'0 0 11{像素}','边框':'none','背景':'transparent',
    '字号':f'13{像素}','行高':f'16{像素}','字重':500,
    '颜色':变量('dsw-alias-label-tertiary'),'光标':'pointer',
})} }}

{前缀}.tab::after{{ {样式({
    '内容':"''",'定位':'absolute','右':0,'下':f'1{像素}','左':0,
    '高度':f'2{像素}','边框圆角':f'2{像素}','背景':'transparent',
})} }}

{前缀}.tabActive{{ {样式({
    '颜色':变量('dsw-alias-state-business-primary'),
})} }}

{前缀}.tabActive::after{{ {样式({
    '背景':变量('dsw-alias-state-business-primary'),
})} }}

{前缀}.body{{ {样式({
    '定位':'relative','显示':'flex','弹性':1,'弹性方向':'column','最小高度':0,
    变量('dsh-chat-content-width'):'var(--dsh-chat-user-width, clamp(680px, 64cqw, 920px))',
    变量('dsh-composer-card-max-width'):'calc(var(--dsh-chat-content-width) + 32px)',
    变量('dsh-composer-side-clearance'):f'16{像素}',
    变量('dsh-composer-dock-inset'):f'8{像素}',
})} }}

{前缀}.embeddedBody{{ {样式({
    '溢出':'hidden',
    变量('dsh-chat-content-width'):'min(calc(100% - 32px), 920px)',
    变量('dsh-composer-card-max-width'):'min(calc(100% - 16px), 952px)',
    变量('dsh-composer-side-clearance'):f'8{像素}',
    变量('dsh-composer-dock-inset'):f'8{像素}',
})} }}

{前缀}.viewArea{{ {样式({
    '显示':'flex','弹性':1,'弹性方向':'column','最小高度':0,
})} }}

{前缀}.composerStack{{ {样式({
    变量('dsh-composer-stack-gap'):f'6{像素}',
    '显示':'flex','弹性方向':'column','间距':'var(--dsh-composer-stack-gap)',
})} }}

{前缀}.composerSeat{{ {样式({
    '显示':'flex','弹性':'none','弹性方向':'column',
    变量('dsh-composer-text-max-height'):f'336{像素}',
})} }}

{前缀}.root[data-phase='active']{{ {样式({'溢出':'hidden'})} }}

{前缀}.root[data-phase='active'] {前缀}.header{{ {样式({'弹性':'none'})} }}

{前缀}.scrollBody{{ {样式({
    '显示':'flex','弹性':1,'弹性方向':'column','最小高度':0,
    '垂直溢出':'auto','水平溢出':'hidden','滚动条槽':'stable',
})} }}

{前缀}.root[data-phase='active'] {前缀}.viewArea{{ {样式({
    '弹性':'1 0 auto','最小高度':'auto',
})} }}

{前缀}.root[data-phase='active'] {前缀}.composerSeat{{ {样式({
    '定位':'sticky','下':0,'层叠顺序':7,
    '背景':'linear-gradient(180deg, color-mix(in srgb, var(--dsw-alias-bg-base) 0%, transparent) 0px, var(--dsw-alias-bg-base) 36px)',
})} }}

{前缀}.scrollBody:has([data-conversation-composer-overlay]){{ {样式({
    '定位':'relative','水平溢出':'hidden','垂直溢出':'auto','滚动条槽':'auto',
})} }}

{前缀}.scrollBody:has([data-conversation-composer-overlay]) > :global([data-slot='conversation.session']) > {前缀}.viewArea{{ {样式({
    '弹性':'1 1 0','最小高度':0,'溢出':'hidden',
})} }}

{前缀}.scrollBody:has([data-conversation-composer-overlay]) > {前缀}.composerSeat{{ {样式({
    '定位':'absolute','右':变量('dsh-scrollbar-width'),'下':0,'左':0,
})} }}

{前缀}.composerHero{{ {样式({
    '定位':'relative','自身交叉轴对齐':'center','间距':f'8{像素}',
    '下内边距':f'32{像素}',
    '宽度':'min(calc(var(--dsh-composer-card-max-width) + 2 * var(--dsh-composer-side-clearance)), 100%)',
    '层叠顺序':1,
})} }}

{前缀}.heroGlow{{ {样式({
    '定位':'absolute','左':'50%','下':f'92{像素}','层叠顺序':-1,
    '宽度':'calc(100% * 1051 / 776)','宽高比':'1051 / 468',
    '变换':'translate(-50%, 50%)','指针事件':'none',
})} }}

{前缀}.heroWorkspaceRow{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'2{像素}',
    '最小宽度':0,'上外边距':f'4{像素}','左内边距':f'20{像素}',
})} }}

{前缀}.root[data-phase='hero'] {前缀}.scrollBody{{ {样式({
    '主轴对齐':'center','垂直溢出':'auto',
})} }}

{前缀}.root[data-phase='hero'] {前缀}.scrollBody:has([data-conversation-view]:not([data-conversation-view='chat'])){{ {样式({
    '主轴对齐':'flex-start',
})} }}

{前缀}.root[data-phase='hero'] {前缀}.scrollBody:has([data-conversation-view]:not([data-conversation-view='chat'])) {前缀}.composerHero{{ {样式({
    '自身交叉轴对齐':'stretch','宽度':'auto','下内边距':0,
})} }}

{前缀}.root[data-phase='hero'] {前缀}.scrollBody:has([data-conversation-view]:not([data-conversation-view='chat'])) [data-hero-chrome],{前缀}.root[data-phase='hero'] {前缀}.scrollBody:has([data-conversation-view]:not([data-conversation-view='chat'])) {前缀}.heroWorkspaceRow{{ {样式({
    '显示':'none',
})} }}

{前缀}.root[data-phase='settling'] {前缀}.composerSeat{{ {样式({
    '可见性':'hidden',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'会话根样式',
}]
