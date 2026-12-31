'会话检查器的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='session-inspector'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root{{ {样式({
    '--dsh-scrollbar-thumb':变量('dsw-alias-scrollbar-bg-l2'),
    '--dsh-scrollbar-thumb-hover':变量('dsw-alias-scrollbar-hover-l2'),
    '显示':'flex','弹性':'1 1 0','弹性方向':'column',
    '最小高度':0,'最小宽度':0,'溢出':'hidden',
    '颜色':变量('dsw-alias-label-primary'),
    '字号':f'11{像素}','高度':'100%',
})} }}

{前缀}.toolbar{{ {样式({
    '显示':'flex','弹性':'none','交叉轴对齐':'center','间距':f'8{像素}',
    '内边距':f'6{像素} 8{像素}',
    '下边框':f'0.5{像素} solid var({变量('dsw-alias-border-l2')})',
})} }}

{前缀}.toolbar span:first-child{{ {样式({'弹性':1})} }}

{前缀}.toolbar button,{前缀}.record,{前缀}.preview,{前缀}.disclosure{{ {样式({
    '边框':'none','背景':'transparent','颜色':'inherit',
    '字体':'inherit','光标':'pointer',
})} }}

{前缀}.toolbar button:disabled{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),'光标':'default',
})} }}

{前缀}.scroller{{ {样式({
    '弹性':1,'最小高度':0,'溢出':'auto','溢出锚点':'none',
})} }}

{前缀}.table{{ {样式({
    '宽度':'100%','最小宽度':f'660{像素}','表格布局':'fixed',
    '边框合并':'collapse','字体族':'monospace',
})} }}

{前缀}.table th{{ {样式({
    '定位':'sticky','上':0,'层叠顺序':10,
    '背景':变量('dsw-alias-bg-module-platform'),'文本对齐':'left',
})} }}

{前缀}.table th,{前缀}.table td{{ {样式({
    '盒模型':'border-box','高度':f'30{像素}',
    '内边距':f'4{像素} 8{像素}',
    '下边框':f'0.5{像素} solid var({变量('dsw-alias-border-l1')})',
    '空白':'nowrap','溢出':'hidden','文本溢出':'ellipsis',
})} }}

{前缀}.idColumn{{ {样式({'宽度':f'64{像素}'})} }}
{前缀}.typeColumn{{ {样式({'宽度':f'190{像素}'})} }}

{前缀}.typeHeader{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'6{像素}',
})} }}

{前缀}.typeFilterButton{{ {样式({
    '显示':'inline-flex','边框':'none','边框圆角':f'3{像素}',
    '内边距':f'2{像素}','背景':'transparent','颜色':'inherit','光标':'pointer',
})} }}

{前缀}.typeFilterButton:hover,{前缀}.typeFilterButton[aria-pressed='true']{{ {样式({
    '颜色':变量('dsw-alias-state-business-primary'),
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.typeFilterPanel{{ {样式({
    '定位':'fixed','层叠顺序':1250,'宽度':f'290{像素}',
    '最大宽度':f'calc(100vw - 24{像素})',
    '最大高度':f'calc(100vh - 24{像素})',
    '溢出':'auto','盒模型':'border-box','内边距':f'10{像素}',
    '颜色':变量('dsw-alias-label-primary'),'字号':f'11{像素}',
    '边框圆角':变量('dsw-radius-md'),'隔离':'isolate',
})} }}

/* 菜单材质：原来由菜单表面组件提供背板，这里用伪元素补回同一层背景与模糊 */
{前缀}.typeFilterPanel::before{{ {样式({
    '内容':"''",'定位':'absolute','内嵌':0,'层叠顺序':-1,
    '边框圆角':'inherit',
    '背景':变量('dsw-menu-surface-fill'),
    '背景滤镜':变量('dsw-menu-backdrop-filter'),
    '指针事件':'none',
})} }}

{前缀}.typeFilterInput{{ {样式({
    '宽度':'100%','盒模型':'border-box','内边距':f'5{像素} 6{像素}',
    '边框':f'0.5{像素} solid var({变量('dsw-alias-border-l2')})',
    '边框圆角':f'4{像素}','背景':'transparent',
    '颜色':'inherit','字体':'inherit',
})} }}

{前缀}.typeFilterHelp{{ {样式({
    '外边距':f'6{像素} 0','颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.typeFilterOptions{{ {样式({
    '最大高度':f'180{像素}','溢出':'auto',
})} }}

{前缀}.typeFilterOptions button{{ {样式({
    '显示':'block','宽度':'100%','内边距':f'4{像素} 6{像素}',
    '边框':'none','背景':'transparent','颜色':'inherit','字体':'inherit',
    '文本对齐':'left','溢出':'hidden','文本溢出':'ellipsis',
    '空白':'nowrap','光标':'pointer',
})} }}

{前缀}.typeFilterOptions button:hover,{前缀}.typeFilterOptions button[aria-selected='true']{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
    '颜色':变量('dsw-alias-state-business-primary'),
})} }}

{前缀}.typeFilterActions{{ {样式({
    '显示':'flex','主轴对齐':'flex-end','间距':f'8{像素}',
    '上外边距':f'8{像素}',
})} }}

{前缀}.typeFilterActions button{{ {样式({
    '边框':f'0.5{像素} solid var({变量('dsw-alias-border-l2')})',
    '边框圆角':f'4{像素}','内边距':f'3{像素} 6{像素}',
    '背景':'transparent','颜色':'inherit','字体':'inherit','光标':'pointer',
})} }}

{前缀}.contextRow .record{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.locationColumn{{ {样式({'宽度':f'65{像素}'})} }}
{前缀}.timeColumn{{ {样式({'宽度':f'100{像素}'})} }}

{前缀}.table tr:hover,{前缀}.selected{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.sticky{{ {样式({'定位':'sticky'})} }}

{前缀}.table .sticky,{前缀}.table .sticky:hover{{ {样式({
    '背景':变量('dsw-alias-bg-module-platform'),
})} }}

{前缀}.sticky.selected .record{{ {样式({
    '颜色':变量('dsw-alias-state-business-primary'),
})} }}

{前缀}.identity{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.identityText{{ {样式({
    '显示':'block','溢出':'hidden','文本溢出':'ellipsis',
})} }}

{前缀}.disclosure{{ {样式({'宽度':f'16{像素}','内边距':0})} }}

{前缀}.record,{前缀}.preview{{ {样式({'内边距':0,'文本对齐':'left'})} }}

{前缀}.preview{{ {样式({
    '显示':'block','宽度':'100%','溢出':'hidden','文本溢出':'ellipsis',
})} }}

{前缀}.details{{ {样式({
    '显示':'flex','弹性':'0 0 40%','弹性方向':'column',
    '最小高度':0,'最大高度':'80%','溢出':'hidden',
})} }}

{前缀}.detailsResize{{ {样式({
    '弹性':'none','高度':f'5{像素}','光标':'row-resize',
    '触摸动作':'none','用户选择':'none',
    '背景':变量('dsw-alias-border-l2'),
})} }}

{前缀}.detailsResize:hover,{前缀}.detailsResize:active,{前缀}.detailsResize:focus-visible{{ {样式({
    '背景':变量('dsw-alias-state-business-primary'),
})} }}

{前缀}.details pre{{ {样式({
    '弹性':1,'最小高度':0,'外边距':0,'内边距':f'8{像素}',
    '字号':'inherit','溢出':'auto','空白':'pre-wrap',
    '溢出换行':'anywhere',
})} }}

{前缀}.modeSelector{{ {样式({
    '边框':'none','背景':变量('dsw-alias-bg-module-platform'),
    '颜色':'inherit','字体':'inherit','内边距':f'2{像素} 4{像素}',
})} }}

{前缀}.modeControls{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'6{像素}',
    '垂直对齐':'middle',
})} }}

{前缀}.pickButton{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '边框圆角':f'4{像素}','内边距':f'3{像素}',
})} }}

{前缀}.pickButton:hover,{前缀}.pickButton[aria-pressed='true']{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
    '颜色':变量('dsw-alias-state-business-primary'),
})} }}

{前缀}.pickNotice{{ {样式({
    '弹性':'none','内边距':f'4{像素} 8{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
    '下边框':f'0.5{像素} solid var({变量('dsw-alias-border-l1')})',
})} }}

{前缀}.chatPick{{ {样式({
    '定位':'fixed','层叠顺序':1201,'指针事件':'none',
    '背景':f"color-mix(in srgb, var({变量('dsw-alias-state-business-primary')}) 15%, transparent)",
    '轮廓':f"1{像素} solid var({变量('dsw-alias-state-business-primary')})",
    '边框圆角':f'4{像素}',
})} }}

{前缀}.chatPickMask{{ {样式({
    '定位':'fixed','层叠顺序':1200,'指针事件':'auto',
    '背景':'transparent','光标':'crosshair','触摸动作':'none',
})} }}

{前缀}.chatReveal{{ {样式({
    '定位':'fixed','层叠顺序':1200,'指针事件':'none',
    '边框圆角':f'6{像素}',
    '背景':变量('dsw-specific-bubble-highlight'),
    '轮廓':f"1{像素} solid var({变量('dsw-alias-state-business-primary')})",
})} }}

/* 定位闪框的淡出。桥没有 element.animate()，动画放在这条 CSS 里，回收由定位器按同一时长定时摘掉 */
{前缀}.chatRevealFlash{{ {样式({
    '动画名称':'dsh-session-inspector-reveal',
    '动画时长':'700ms','动画时间函数':'ease-out',
    '动画填充模式':'forwards',
})} }}

@keyframes dsh-session-inspector-reveal{{
    0%{{ {样式({'不透明度':0.65})} }}
    40%{{ {样式({'不透明度':0.1})} }}
    70%{{ {样式({'不透明度':0.5})} }}
    100%{{ {样式({'不透明度':0})} }}
}}

/* 读者要求减少动效时不留残影。定位器这时根本不建闪框，这一条只是兜住样式侧的意外 */
@media (prefers-reduced-motion: reduce){{
    {前缀}.chatRevealFlash{{ {样式({'动画':'none','不透明度':0})} }}
}}

{前缀}.objectDetails{{ {样式({
    '弹性':1,'最小高度':0,'溢出':'auto','内边距':f'8{像素}',
})} }}

{前缀}.objectTree,{前缀}.objectTree ul{{ {样式({
    '外边距':0,'行起始内边距':f'16{像素}','列表样式':'none',
    '字体族':'monospace',
})} }}

{前缀}.objectTree li{{ {样式({
    '内边距':f'2{像素} 0','溢出换行':'anywhere','空白':'pre-wrap',
})} }}

{前缀}.objectTree summary{{ {样式({'光标':'pointer'})} }}

{前缀}.objectField{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.objectValue{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.objectMuted{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.objectReference,{前缀}.objectBreadcrumbs button{{ {样式({
    '边框':'none','背景':'transparent','内边距':0,
    '颜色':变量('dsw-alias-state-business-primary'),
    '光标':'pointer','字体':'inherit','文本对齐':'left',
})} }}

{前缀}.objectReference:hover{{ {样式({'文本装饰':'underline'})} }}

{前缀}.objectBreadcrumbs{{ {样式({
    '定位':'sticky','上':f'-8{像素}','层叠顺序':1,
    '外边距':f'-8{像素} -8{像素} 8{像素}',
    '内边距':f'6{像素} 8{像素}','溢出':'auto',
    '背景':变量('dsw-alias-bg-module-platform'),
    '下边框':f'0.5{像素} solid var({变量('dsw-alias-border-l1')})',
})} }}

{前缀}.objectBreadcrumbs ol{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'6{像素}',
    '列表样式':'none','外边距':0,'内边距':0,
})} }}

{前缀}.objectBreadcrumbs li{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'6{像素}','弹性':'none',
})} }}

{前缀}.objectBreadcrumbs button{{ {样式({
    '最大宽度':f'180{像素}','溢出':'hidden',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.objectBreadcrumbs button:disabled{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),'光标':'default',
})} }}

{前缀}.empty{{ {样式({
    '内边距':f'12{像素}','颜色':变量('dsw-alias-label-tertiary'),
})} }}

@media (prefers-reduced-motion: reduce) {{
 {前缀}.table tr{{ {样式({'动画':'none'})} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'会话检查器样式',
}]
