'轨迹表的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='trajectory-table'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.split{{ {样式({
    变量('dsh-scrollbar-thumb'):'var(--dsw-alias-scrollbar-bg-l2)',
    变量('dsh-scrollbar-thumb-hover'):'var(--dsw-alias-scrollbar-hover-l2)',
    '定位':'relative','显示':'flex','弹性':1,'宽度':'100%',
    '最小高度':'0','溢出':'hidden',
    '背景':变量('dsw-alias-bg-layer-1'),
    '容器类型':'inline-size',
})} }}

{前缀}.tablePane{{ {样式({
    '定位':'relative','弹性':1,'最小宽度':'0',
    '水平溢出':'hidden','垂直溢出':'auto',
    '下内边距':'var(--dsh-trajectory-bottom-clearance, 0px)',
    '容器':'trajectory-table / inline-size',
})} }}

{前缀}.historyLoading{{ {样式({
    '定位':'sticky','层叠顺序':5,'上':0,'高度':0,
    '溢出':'visible','指针事件':'none',
})} }}

{前缀}.historyLoadingBar{{ {样式({
    '显示':'flex','宽度':'100%','高度':f'30{像素}',
    '交叉轴对齐':'center','主轴对齐':'center','间距':f'6{像素}',
    '盒模型':'border-box',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '背景':变量('dsw-alias-bg-layer-1'),
    '颜色':变量('dsw-alias-label-secondary'),
    '字体':变量('dsw-font-xxs-12'),
})} }}

{前缀}.table tbody .historyLoadRow td{{ {样式({
    '高度':f'30{像素}','内边距':0,
})} }}

{前缀}.table tbody .historyLoadRow + tr[data-turn-start='true'] td::before{{ {样式({
    '内容':'none',
})} }}

{前缀}.historyLoadButton{{ {样式({
    '显示':'flex','宽度':'100%','高度':f'29{像素}',
    '交叉轴对齐':'center','主轴对齐':'center','间距':f'6{像素}',
    '边框':0,'背景':变量('dsw-alias-bg-layer-1'),
    '颜色':变量('dsw-alias-label-secondary'),
    '光标':'pointer','字体':变量('dsw-font-xxs-12'),
})} }}

{前缀}.historyLoadButton:hover:not(:disabled){{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.historyLoadButton:disabled{{ {样式({'光标':'default'})} }}

{前缀}.table:not([data-scroll-ready='true']){{ {样式({'可见性':'hidden'})} }}

{前缀}.table{{ {样式({
    变量('trajectory-turn-accent'):'color-mix(in srgb, var(--dsw-static-blue-500) 22%, var(--dsw-alias-bg-layer-1))',
    '宽度':'100%','最小宽度':'0','边框间距':0,'表格布局':'fixed',
    '颜色':变量('dsw-alias-label-primary'),
    '背景':变量('dsw-alias-bg-layer-1'),
    '字体':变量('dsw-font-xxs-12'),
})} }}

{前缀}.table td{{ {样式({
    '盒模型':'border-box','高度':f'30{像素}','内边距':f'0 8{像素}',
    '溢出':'hidden',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.table tbody tr:not([data-collapsed-summary]):not([data-virtual-spacer]):not([data-history-load]){{ {样式({
    '光标':'default','轮廓':'none',
})} }}

{前缀}.table tbody tr[data-timeline-focus='outside']{{ {样式({'不透明度':0.24})} }}

{前缀}.table tbody tr:not([data-collapsed-summary]):not([data-virtual-spacer]):not([data-history-load]):not([data-selected='true']):hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.table tbody tr[data-request-only='true'] td{{ {样式({
    '高度':0,'上内边距':0,'下内边距':0,'下边框':0,
})} }}

{前缀}.table tbody tr[data-selected='true']{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-active'),
})} }}

{前缀}.requestBoundaryControl{{ {样式({
    '定位':'absolute','层叠顺序':6,'上':f'-8{像素}',
    '左':'calc(12px + var(--request-boundary-offset, 0px))',
    '宽度':f'16{像素}','高度':f'16{像素}','内边距':0,'边框':0,
    '背景':'transparent','光标':'pointer',
})} }}

{前缀}.requestBoundaryControl::before{{ {样式({
    '定位':'absolute','上':f'5.5{像素}','左':f'5.5{像素}',
    '宽度':f'5{像素}','高度':f'5{像素}','边框圆角':'50%','角形状':'round',
    '背景':变量('dsw-alias-label-caption'),
    '内容':"''",
})} }}

{前缀}.event{{ {样式({
    '定位':'relative','溢出':'visible',
    '右内边距':f'4{像素}','左内边距':f'36{像素}',
})} }}

{前缀}.eventInner{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'flex-start',
    '最小宽度':'0','高度':'100%',
})} }}

{前缀}.kindSlot{{ {样式({
    '显示':'flex','弹性':'none',
    '交叉轴对齐':'flex-end','主轴对齐':'flex-end',
    '宽度':f'76{像素}',
})} }}

{前缀}.kindTag{{ {样式({
    '显示':'inline-flex','弹性':'none','交叉轴对齐':'center','盒模型':'border-box',
    '高度':f'19{像素}','内边距':f'0 5{像素}',
    '边框':f'1{像素} solid transparent',
    '边框圆角':变量('dsw-radius-xs'),
    '字号':f'10{像素}','行高':f'16{像素}','字重':650,
    '用户选择':'none',
})} }}

{前缀}.kindTagIcon{{ {样式({
    '显示':'inline-flex','宽度':0,'高度':f'13{像素}',
    '溢出':'hidden','不透明度':0,
})} }}

{前缀}.kindTagLabel{{ {样式({
    '显示':'inline-block','最大宽度':f'72{像素}',
    '溢出':'hidden','空白':'nowrap',
})} }}

{前缀}.content{{ {样式({
    '左内边距':f'4{像素}',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.user{{ {样式({
    '颜色':变量('dsw-alias-state-business-primary'),
    '背景':变量('dsw-alias-state-business-tertiary'),
})} }}

{前缀}.systemNeutral{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
    '背景':变量('dsw-alias-bg-module-platform'),
})} }}

{前缀}.contextGreen{{ {样式({
    '颜色':'color-mix(in srgb, var(--dsw-alias-state-success-primary) 68%, var(--dsw-alias-label-secondary))',
    '背景':变量('dsw-alias-state-success-tertiary'),
})} }}

{前缀}.compacted{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
    '背景':变量('dsw-alias-bg-module-platform'),
})} }}

{前缀}.assistantVioletBright{{ {样式({
    '颜色':'color-mix(in srgb, var(--dsw-alias-brand-primary-new-colorprimary-new-color) 60%, var(--dsw-alias-state-error-secondary))',
    '背景':'color-mix(in srgb, color-mix(in srgb, var(--dsw-alias-brand-primary-new-colorprimary-new-color) 55%, var(--dsw-alias-state-error-secondary)) 15%, var(--dsw-alias-bg-layer-1))',
})} }}

{前缀}.toolAmber{{ {样式({
    '颜色':变量('dsw-alias-state-warn-label'),
    '背景':变量('dsw-alias-state-warn-tertiary'),
})} }}

{前缀}.subtoolAmber{{ {样式({
    '颜色':'color-mix(in srgb, var(--dsw-alias-state-warn-label) 62%, var(--dsw-alias-label-tertiary))',
    '背景':'color-mix(in srgb, var(--dsw-alias-state-warn-tertiary) 58%, var(--dsw-alias-bg-layer-1))',
})} }}

{前缀}.contentText,{前缀}.resultRequest,{前缀}.inlineResultText{{ {样式({
    '显示':'block','最小宽度':'0','溢出':'hidden',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.resultPreview{{ {样式({
    '显示':'grid',
    '网格列模板':'clamp(180px, var(--trajectory-tool-request-width, calc(36cqw - 56px)), 480px) minmax(0, 1fr)',
    '交叉轴对齐':'center','最小宽度':'0','间距':f'8{像素}',
})} }}

{前缀}.inlineResult{{ {样式({
    '显示':'flex','交叉轴对齐':'center','最小宽度':'0',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.noOutputText{{ {样式({'颜色':变量('dsw-alias-label-caption')})} }}

{前缀}.arrow{{ {样式({
    '弹性':'none','右外边距':f'8{像素}',
    '颜色':变量('dsw-alias-label-caption'),
})} }}

{前缀}.error,{前缀}.overview dd.error{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.table tbody tr[data-collapsed-summary='turn'] td,{前缀}.table tbody tr[data-collapsed-summary='assistant'] td{{ {样式({
    '高度':f'20{像素}',
})} }}

{前缀}.table tbody tr[data-collapsed-summary]{{ {样式({'光标':'pointer'})} }}

{前缀}.collapsedTurnContent{{ {样式({
    '显示':'flex','交叉轴对齐':'center','最小宽度':'0',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.collapsedTurnEllipsis{{ {样式({
    '弹性':'none','右外边距':f'6{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.collapsedTurnText{{ {样式({
    '最小宽度':'0','溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.details{{ {样式({
    '定位':'relative','显示':'flex','弹性':'none','弹性方向':'column',
    '宽度':'clamp(320px, 38%, 440px)',
    '最大宽度':'calc(100% - 280px)',
    '最小宽度':'0','最小高度':'0',
    '左边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '背景':变量('dsw-alias-bg-layer-1'),
})} }}

{前缀}.detailsHeader{{ {样式({
    '显示':'flex','弹性':'none','交叉轴对齐':'center','主轴对齐':'space-between',
    '盒模型':'border-box','高度':f'42{像素}',
    '内边距':f'0 8{像素} 0 12{像素}',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
})} }}

{前缀}.detailsTitle{{ {样式({
    '显示':'flex','交叉轴对齐':'center','最小宽度':'0','间距':f'8{像素}',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.requestDetailsName{{ {样式({
    '弹性':'none','字体':'500 12px/16px var(--ds-font-family-code)',
})} }}

{前缀}.detailsLocation{{ {样式({
    '最小宽度':'0','溢出':'hidden',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字体':'11px/16px var(--ds-font-family-code)',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.close{{ {样式({
    '显示':'inline-flex','宽度':f'28{像素}','高度':f'28{像素}',
    '交叉轴对齐':'center','主轴对齐':'center','内边距':0,'边框':0,
    '边框圆角':变量('dsw-radius-sm'),
    '颜色':变量('dsw-alias-label-secondary'),
    '背景':'transparent','光标':'pointer','字号':f'18{像素}',
})} }}

{前缀}.detailTabs{{ {样式({
    '显示':'flex','弹性':'none','高度':f'34{像素}',
    '内边距':f'0 8{像素}','间距':f'1{像素}',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '水平溢出':'auto',
})} }}

{前缀}.detailTab{{ {样式({
    '弹性':'none','内边距':f'0 9{像素}','边框':0,
    '颜色':变量('dsw-alias-label-tertiary'),
    '背景':'transparent','光标':'pointer',
    '字体':变量('dsw-font-xs-13'),
})} }}

{前缀}.detailTabActive{{ {样式({
    '颜色':变量('dsw-alias-state-business-primary'),
})} }}

{前缀}.detailBody{{ {样式({
    '弹性':1,'最小高度':'0','溢出':'auto',
})} }}

{前缀}.overview{{ {样式({
    '外边距':0,'内边距':f'8{像素} 0',
    '字体':变量('dsw-font-xs-13'),
})} }}

{前缀}.overview > div{{ {样式({
    '显示':'grid','网格列模板':'94px minmax(0, 1fr)',
    '最小高度':f'22{像素}','内边距':f'0 14{像素}',
    '交叉轴对齐':'center',
})} }}

{前缀}.overview dt{{ {样式({'颜色':变量('dsw-alias-label-tertiary')})} }}

{前缀}.overview dd{{ {样式({
    '最小宽度':'0','外边距':0,'溢出':'hidden',
    '颜色':变量('dsw-alias-label-primary'),
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.noPayload{{ {样式({
    '外边距':0,'内边距':f'18{像素} 14{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字体':变量('dsw-font-xs-13'),
})} }}

{前缀}.markdownPayload,{前缀}.jsonPayload{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
    '内边距':f'14{像素}',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'轨迹表样式',
}]
