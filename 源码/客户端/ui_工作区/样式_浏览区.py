'工作区浏览区的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','所有样式']

样式模块='workspace-browser'
前缀=f'[data-dsh-css="{样式模块}"]'

#最左复合选择器是 :global 时，前缀落在紧随其后的第一个类上
样式文本=f'''
{前缀}.root{{ {样式({
    变量('dsh-session-list-edge-inset'):'var(--dsh-sidebar-inline-padding)',
    变量('dsh-session-list-scrollbar-width'):f'5{像素}',
    变量('dsh-session-list-scrollbar-offset'):f'2{像素}',
    '弹性':1,'最小高度':0,'显示':'flex','弹性方向':'column',
    '盒模型':'border-box','右内边距':变量('dsh-session-list-edge-inset'),
})} }}

{前缀}.root.rail{{ {样式({'右内边距':0})} }}

{前缀}.iconButton{{ {样式({
    '弹性':'none','显示':'inline-flex',
    '交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'28{像素}','高度':f'28{像素}',
    '边框':'none','边框圆角':变量('dsw-radius-sm'),
    '内边距':0,'背景':'transparent','光标':'pointer',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.iconButton:focus-visible,{前缀}.searchButton:focus-visible,{前缀}.clearButton:focus-visible{{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'-2{像素}',
})} }}

{前缀}.iconButton:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.viewOptionsMenu{{ {样式({'最小宽度':f'200{像素}'})} }}

{前缀}.sectionHeader{{ {样式({
    '弹性':'none','显示':'flex','交叉轴对齐':'center',
    '主轴对齐':'flex-end','间距':f'4{像素}','高度':f'36{像素}',
    '左内边距':f'4{像素}','下外边距':f'4{像素}','盒模型':'border-box',
    '边框圆角':变量('dsw-radius-md'),'溢出':'hidden',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.root:not(.rail) .sectionHeader{{ {样式({
    '上外边距':f'2{像素}','右外边距':f'-4{像素}',
})} }}

{前缀}.sectionLabel{{ {样式({
    '弹性':'none','最大宽度':'45%','最小宽度':'0','溢出':'hidden',
    '空白':'nowrap','行高':f'20{像素}','不透明度':1,
    '可见性':'visible',
    '过渡':f'''max-width {180*毫秒} var(--ds-ease-in-out),
    margin-right {180*毫秒} var(--ds-ease-in-out),
    opacity {120*毫秒} var(--ds-ease-in-out),
    transform {180*毫秒} var(--ds-ease-in-out),
    visibility 0s linear''',
})} }}

{前缀}.sectionLabelHidden{{ {样式({
    '最大宽度':0,'右外边距':f'-4{像素}','不透明度':0,
    '变换':f'translateX(-{4*像素})','可见性':'hidden',
    '过渡延迟':'0s, 0s, 0s, 0s, 180ms',
})} }}

{前缀}.searchSlot{{ {样式({
    '弹性':1,'最大宽度':f'28{像素}','最小宽度':'0','显示':'flex',
    '交叉轴对齐':'center','左外边距':'auto','左内边距':0,
    '盒模型':'border-box',
    '过渡':f'''max-width {180*毫秒} var(--ds-ease-in-out),
    padding-left {180*毫秒} var(--ds-ease-in-out)''',
})} }}

{前缀}.searchSlotExpanded{{ {样式({
    '最大宽度':'100%','左内边距':0,
})} }}

{前缀}.headerActions{{ {样式({
    '弹性':'none','显示':'flex','交叉轴对齐':'center','间距':f'4{像素}',
    '最大宽度':f'60{像素}','不透明度':1,'溢出':'hidden',
    '可见性':'visible',
    '过渡':f'''max-width {180*毫秒} var(--ds-ease-in-out),
    opacity {120*毫秒} var(--ds-ease-in-out),
    transform {180*毫秒} var(--ds-ease-in-out),
    visibility 0s linear''',
})} }}

{前缀}.headerActionsHidden{{ {样式({
    '最大宽度':0,'不透明度':0,'变换':f'translateX({4*像素})',
    '可见性':'hidden','指针事件':'none',
    '过渡延迟':'0s, 0s, 0s, 180ms',
})} }}

{前缀}.search{{ {样式({
    '弹性':'none','显示':'flex','交叉轴对齐':'center','间距':0,
    '宽度':'100%','高度':f'28{像素}','外边距':0,'内边距':0,
    '盒模型':'border-box','边框':'none',
    '边框圆角':变量('dsw-radius-sm'),'背景':'transparent',
    '光标':'text','颜色':变量('dsw-alias-label-secondary'),
    '溢出':'hidden',
    '过渡':f'''width {180*毫秒} var(--ds-ease-in-out),
    padding {180*毫秒} var(--ds-ease-in-out),
    border-color {180*毫秒} var(--ds-ease-in-out),
    background-color {180*毫秒} var(--ds-ease-in-out)''',
})} }}

{前缀}.searchExpanded{{ {样式({
    '宽度':'calc(100% + 4px)','高度':f'30{像素}',
    '行向外边距':f'-2{像素}','内边距':f'0 {4*像素} 0 0',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':变量('dsw-radius-md'),'背景':'transparent',
    '颜色':变量('dsw-alias-label-caption'),
})} }}

{前缀}.searchButton{{ {样式({
    '弹性':'none','显示':'inline-flex',
    '交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'28{像素}','高度':f'28{像素}',
    '边框':'none','边框圆角':变量('dsw-radius-sm'),
    '内边距':0,'背景':'transparent','光标':'pointer',
    '颜色':'inherit',
})} }}

{前缀}.searchExpanded .searchButton{{ {样式({
    '宽度':f'28{像素}','高度':f'30{像素}',
})} }}

{前缀}.searchButton:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.searchExpanded .searchButton:hover{{ {样式({
    '背景':'transparent',
})} }}

{前缀}.searchInput{{ {样式({
    '弹性':1,'宽度':0,'最小宽度':'0','边框':'none','轮廓':'none',
    '背景':'transparent','不透明度':0,'指针事件':'none',
    '字号':f'13{像素}','行高':f'18{像素}',
    '颜色':变量('dsw-alias-label-primary'),
    '过渡':f'opacity {120*毫秒} var(--ds-ease-in-out)',
})} }}

{前缀}.searchExpanded .searchInput{{ {样式({
    '左外边距':f'-2{像素}','不透明度':1,'指针事件':'auto',
})} }}

{前缀}.searchInput::placeholder{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.clearButton{{ {样式({
    '弹性':'none','显示':'inline-flex',
    '交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'24{像素}','高度':f'24{像素}',
    '边框':'none','边框圆角':变量('dsw-radius-sm'),
    '内边距':0,'背景':'transparent','光标':'pointer',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.clearButton:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.rail .sectionHeader{{ {样式({
    '间距':0,'左内边距':0,'下外边距':f'12{像素}',
    '主轴对齐':'flex-start',
})} }}

{前缀}.rail .headerActions{{ {样式({'最大宽度':'none'})} }}

{前缀}.rail .iconButton{{ {样式({
    '宽度':f'36{像素}','高度':f'36{像素}',
    '边框圆角':变量('dsw-radius-md'),
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.rail .search{{ {样式({
    '宽度':f'36{像素}','高度':f'36{像素}','内边距':0,
    '外边距':f'0 0 {12*像素}','间距':0,
    '边框圆角':变量('dsw-radius-md'),
    '边框颜色':'transparent','背景':'transparent',
})} }}

{前缀}.rail .searchButton{{ {样式({
    '宽度':f'36{像素}','高度':f'36{像素}',
    '边框圆角':变量('dsw-radius-md'),
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.rail .searchButton:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.listArea{{ {样式({
    '弹性':1,'最小高度':0,'显示':'flex','弹性方向':'column',
    '左外边距':f'-4{像素}',
    '右外边距':'calc(-1 * var(--dsh-session-list-edge-inset))',
    '左内边距':f'4{像素}','溢出':'visible',
})} }}

{前缀}.rail .listArea{{ {样式({
    '左外边距':0,'右外边距':0,'左内边距':0,
})} }}

{前缀}.treeBody{{ {样式({
    '弹性':1,'最小高度':0,'显示':'flex','弹性方向':'column',
    '定位':'relative',
})} }}

{前缀}.fade{{ {样式({
    '定位':'absolute','左':0,
    '右':变量('dsh-session-list-edge-inset'),'下':0,
    '高度':f'24{像素}',
    '背景':'linear-gradient(to bottom, transparent, var(--dsw-specific-sidebar-fill))',
    '指针事件':'none',
})} }}

:global([data-platform='darwin']) {前缀}.fade{{ {样式({'显示':'none'})} }}

{前缀}.wide{{ {样式({
    '动画':f'{样式模块}-wide-in {200*毫秒} var(--ds-ease-in-out)',
})} }}

@keyframes {样式模块}-wide-in{{
    from{{ {样式({'不透明度':0})} }}
}}

{前缀}.list{{ {样式({
    '弹性':1,'最小高度':0,'垂直溢出':'auto',
    '左外边距':f'-4{像素}',
    '右外边距':变量('dsh-session-list-scrollbar-offset'),
    '左内边距':f'4{像素}',
    '右内边距':'calc(var(--dsh-session-list-edge-inset) - var(--dsh-session-list-scrollbar-width) - var(--dsh-session-list-scrollbar-offset))',
    '下内边距':f'16{像素}','滚动条槽':'stable',
})} }}

{前缀}.flatList > * + *,{前缀}.searchTree > [role='treeitem'] + [role='treeitem'],{前缀}.groupSection > * + *{{ {样式({
    '上外边距':f'2{像素}',
})} }}

{前缀}.searchStatus{{ {样式({
    '内边距':f'{10*像素} {12*像素}',
    '字号':f'12{像素}','行高':f'18{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.skeletonRow{{ {样式({
    '显示':'flex','交叉轴对齐':'flex-start','间距':f'8{像素}',
    '盒模型':'border-box','最小高度':f'48{像素}',
    '内边距':f'{6*像素} {8*像素} {7*像素}',
})} }}

{前缀}.skeletonDot{{ {样式({
    '弹性':'none','宽度':f'16{像素}','高度':f'16{像素}',
    '边框圆角':'50%','角形状':'round',
})} }}

{前缀}.skeletonBars{{ {样式({
    '弹性':1,'最小宽度':'0','显示':'flex',
    '弹性方向':'column','间距':f'6{像素}',
})} }}

{前缀}.skeletonDot,{前缀}.skeletonBar{{ {样式({
    '背景':变量('dsw-alias-bg-skeleton'),
    '动画':f'{样式模块}-search-skeleton 2s cubic-bezier(0.36, 0, 0.64, 1) infinite',
})} }}

{前缀}.skeletonBar{{ {样式({
    '宽度':'65%','高度':f'16{像素}',
    '边框圆角':变量('dsw-radius-xs'),
})} }}

{前缀}.skeletonBarWide{{ {样式({
    '宽度':'90%','高度':f'13{像素}',
})} }}

@keyframes {样式模块}-search-skeleton{{
    0%{{ {样式({'不透明度':1})} }}
    40%{{ {样式({'不透明度':0.6})} }}
    80%, 100%{{ {样式({'不透明度':1})} }}
}}

{前缀}.groupSection{{ {样式({'定位':'relative'})} }}

{前缀}.groupSection + .groupSection{{ {样式({'上外边距':f'4{像素}'})} }}

{前缀}.listTopDropIndicator,{前缀}.workspaceDropBefore::before,{前缀}.workspaceDropAfter::after{{ {样式({
    '内容':"''",'定位':'absolute','层叠顺序':1,
    '左':0,'右':0,'高度':f'12{像素}',
    '背景':'''linear-gradient(
      55deg,
      transparent calc(50% - 1px),
      var(--dsw-alias-state-business-primary) calc(50% - 1px) calc(50% + 1px),
      transparent calc(50% + 1px)
    ) 0 0 / 5px 7px no-repeat,
    linear-gradient(
      125deg,
      transparent calc(50% - 1px),
      var(--dsw-alias-state-business-primary) calc(50% - 1px) calc(50% + 1px),
      transparent calc(50% + 1px)
    ) 0 5px / 5px 7px no-repeat,
    linear-gradient(
      var(--dsw-alias-state-business-primary) 0 0
    ) 4px 5px / calc(100% - 4px) 2px no-repeat''',
    '指针事件':'none',
})} }}

{前缀}.listTopDropIndicator{{ {样式({
    '上':f'-8{像素}','左':0,
    '右':变量('dsh-session-list-edge-inset'),
})} }}

{前缀}.listTopDropActive > .workspaceDropBefore:first-child::before{{ {样式({
    '显示':'none',
})} }}

{前缀}.workspaceDropBefore::before{{ {样式({'上':f'-8{像素}'})} }}

{前缀}.workspaceDropAfter::after{{ {样式({'下':f'-8{像素}'})} }}

{前缀}.sessionOverflowButton{{ {样式({
    '宽度':'100%','高度':f'28{像素}','边框':'none',
    '边框圆角':变量('dsw-radius-sm'),
    '内边距':'0 12px 0 calc(28px + var(--dsh-workspace-indent, 0px))',
    '背景':'transparent','光标':'pointer','文本对齐':'left',
    '字号':f'12{像素}','颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.groupSection > .sessionOverflowButton{{ {样式({'上外边距':0})} }}

{前缀}.sessionOverflowButton:hover{{ {样式({
    '背景':'transparent','颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.empty{{ {样式({
    '内边距':f'{16*像素} {12*像素}',
    '颜色':变量('dsw-alias-label-tertiary'),'字号':f'13{像素}',
})} }}

{前缀}.emptyState{{ {样式({
    '显示':'flex','弹性方向':'column','交叉轴对齐':'center',
    '间距':f'8{像素}','上外边距':f'80{像素}',
    '内边距':f'0 {12*像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'13{像素}','行高':f'20{像素}',
})} }}

{前缀}.emptyState > svg{{ {样式({
    '下外边距':f'4{像素}','颜色':变量('dsw-alias-label-caption'),
})} }}

{前缀}.emptyAction{{ {样式({
    '内边距':0,'边框':'none','背景':'none','光标':'pointer',
    '字号':f'13{像素}','行高':f'20{像素}',
    '颜色':变量('dsw-alias-link'),
})} }}

{前缀}.renameInput{{ {样式({
    '盒模型':'border-box','宽度':'100%','高度':f'44{像素}',
    '内边距':f'{7*像素} {14*像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':变量('dsw-radius-lg'),'轮廓':'none',
    '背景':'transparent','字号':f'14{像素}','字重':400,
    '行高':f'22{像素}','颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.renameInput:disabled{{ {样式({
    '颜色':变量('dsw-alias-label-dimmed'),
})} }}

{前缀}.renameError{{ {样式({
    '上外边距':f'8{像素}','字号':f'12{像素}','行高':f'18{像素}',
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.deleteAction:not(:disabled){{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.deleteStatus{{ {样式({
    '字号':f'12{像素}','行高':f'18{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.archiveActivity{{ {样式({
    '外边距':f'0 0 {8*像素}','左内边距':f'18{像素}',
    '字号':f'13{像素}','行高':f'20{像素}',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.archiveActivity li{{ {样式({'溢出换行':'anywhere'})} }}

@media (prefers-reduced-motion: reduce){{
    {前缀}.wide{{ {样式({'动画':'none'})} }}

    {前缀}.skeletonDot,{前缀}.skeletonBar{{ {样式({'动画':'none'})} }}

    {前缀}.search,{前缀}.sectionLabel,{前缀}.searchSlot,{前缀}.searchInput,{前缀}.headerActions{{ {样式({
        '过渡':'none',
    })} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'工作区浏览区样式',
}]
