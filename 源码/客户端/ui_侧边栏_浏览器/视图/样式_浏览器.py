'侧栏浏览器的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='sidebar-browser'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root{{ {样式({
    '显示':'flex','弹性':'1 1 auto','弹性方向':'column',
    '高度':'100%','最小高度':0,
    '颜色':变量('dsw-alias-label-primary'),
    '背景':变量('dsw-alias-bg-base'),
})} }}

{前缀}.toolbar{{ {样式({
    '显示':'flex','弹性':'0 0 auto','间距':f'4{像素}',
    '交叉轴对齐':'center','盒模型':'border-box',
    '高度':f'38{像素}','内边距':f'5{像素} 6{像素}',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
})} }}

{前缀}.tool{{ {样式({
    '显示':'inline-flex','弹性':'0 0 auto','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'28{像素}','高度':f'28{像素}','内边距':0,
    '颜色':变量('dsw-alias-label-secondary'),
    '背景':'transparent','边框':0,
    '边框圆角':变量('dsw-radius-sm'),'光标':'pointer',
})} }}

{前缀}.tool:hover:not(:disabled){{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.tool:disabled{{ {样式({
    '颜色':变量('dsw-alias-label-quaternary'),'光标':'default',
})} }}

{前缀}.sandboxOff{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
    '背景':'color-mix(in srgb, var(--dsw-alias-state-error-primary) 10%, transparent)',
})} }}

{前缀}.addressBox{{ {样式({
    '定位':'relative','弹性':'1 1 auto','最小宽度':0,
})} }}

{前缀}.address{{ {样式({
    '宽度':'100%','高度':f'28{像素}','盒模型':'border-box',
    '内边距':f'0 34{像素} 0 9{像素}',
    '颜色':变量('dsw-alias-label-primary'),
    '字体':变量('dsw-font-xxs-12'),
    '背景':变量('dsw-alias-bg-layer-1'),
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':变量('dsw-radius-sm'),
})} }}

{前缀}.addressGo{{ {样式({
    '定位':'absolute','上':0,'右':0,
    '可见性':'hidden','不透明度':0,
})} }}

{前缀}.addressBox:focus-within .addressGo{{ {样式({
    '可见性':'visible','不透明度':1,
})} }}

{前缀}.addressUnknown{{ {样式({
    变量('dsh-scrollbar-thumb'):变量('dsw-alias-scrollbar-bg-l2'),
    变量('dsh-scrollbar-thumb-hover'):变量('dsw-alias-scrollbar-hover-l2'),
    '颜色':变量('dsw-alias-label-tertiary'),
    '背景':变量('dsw-alias-bg-layer-2'),
})} }}

{前缀}.addressUnknown:focus{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
    '背景':变量('dsw-alias-bg-layer-1'),
})} }}

{前缀}.addressChanged{{ {样式({
    '定位':'absolute','上':f'6{像素}','右':f'8{像素}',
    '左内边距':f'8{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字体':变量('dsw-font-xxxs-11'),
    '行高':f'16{像素}','指针事件':'none',
    '背景':变量('dsw-alias-bg-layer-2'),
})} }}

{前缀}.addressBox:focus-within .addressChanged{{ {样式({
    '可见性':'hidden','不透明度':0,
})} }}

{前缀}.address:focus{{ {样式({
    '轮廓':f'1{像素} solid var(--dsw-alias-state-business-primary)',
    '轮廓偏移':f'-1{像素}',
})} }}

{前缀}.frame{{ {样式({
    '显示':'flex','弹性':'1 1 auto','宽度':'100%','最小高度':0,
    '边框':0,'背景':变量('dsw-alias-bg-base'),
})} }}

{前缀}.content{{ {样式({
    '定位':'relative','显示':'flex','弹性':'1 1 auto',
    '最小宽度':0,'最小高度':0,
})} }}

{前缀}.viewport{{ {样式({
    '显示':'flex','弹性':'1 1 auto','最小宽度':0,'最小高度':0,
})} }}

{前缀}.placeholder{{ {样式({
    '定位':'absolute','内嵌':0,'显示':'flex','指针事件':'none',
})} }}

{前缀}.restore{{ {样式({
    '定位':'absolute','内嵌':0,'显示':'flex','弹性方向':'column',
    '交叉轴对齐':'center','间距':f'10{像素}','内边距':f'24{像素}',
    '溢出':'auto','文本对齐':'center',
})} }}

{前缀}.restoreLabel{{ {样式({
    '外边距':'auto 0 0',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字体':变量('dsw-font-xxs-12'),
})} }}

{前缀}.restoreTitle{{ {样式({
    '最大宽度':'100%','外边距':0,'溢出换行':'anywhere',
    '字体':变量('dsw-font-xs-13'),'字重':500,
})} }}

{前缀}.restoreUrl{{ {样式({
    '最大宽度':'100%','外边距':0,'溢出换行':'anywhere',
    '颜色':变量('dsw-alias-label-secondary'),
    '字体':变量('dsw-font-xxs-12'),
})} }}

{前缀}.restore > :last-child{{ {样式({
    '弹性收缩':0,'下外边距':'auto',
})} }}

{前缀}.webview{{ {样式({
    '显示':'flex','弹性':'1 1 auto','最小宽度':0,'最小高度':0,
    '宽度':'100%','高度':'100%','边框':0,
    '-webkit-app-region':'no-drag',
})} }}

/* Native guest input must not consume a docking gesture's window events. */
:global(html:has([data-dockkit-pointer])) {前缀}.webview{{ {样式({
    '指针事件':'none',
})} }}

{前缀}.start{{ {样式({
    '显示':'flex','弹性':'1 1 auto','交叉轴对齐':'center','主轴对齐':'center',
    '最小高度':0,'内边距':f'24{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字体':变量('dsw-font-xs-13'),'文本对齐':'center',
})} }}

{前缀}.failure{{ {样式({
    '弹性':'0 0 auto','内边距':f'6{像素} 12{像素}',
    '颜色':变量('dsw-alias-state-error-primary'),
    '字体':变量('dsw-font-xxxs-11'),
    '背景':'color-mix(in srgb, var(--dsw-alias-state-error-primary) 8%, transparent)',
})} }}

{前缀}.sandboxWarning{{ {样式({
    '弹性':'0 0 auto','内边距':f'6{像素} 12{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
    '字体':变量('dsw-font-xxxs-11'),
    '背景':变量('dsw-alias-state-warn-tertiary'),
})} }}

{前缀}.limit{{ {样式({
    '弹性':'0 0 auto','外边距':0,'内边距':f'4{像素} 10{像素}',
    '溢出':'hidden','颜色':变量('dsw-alias-label-tertiary'),
    '字体':变量('dsw-font-xxxs-11'),
    '文本溢出':'ellipsis','空白':'nowrap',
    '上边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
})} }}

{前缀}.titleIcon{{ {样式({
    '弹性':'0 0 auto','右外边距':f'4{像素}',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'侧栏浏览器样式',
}]
