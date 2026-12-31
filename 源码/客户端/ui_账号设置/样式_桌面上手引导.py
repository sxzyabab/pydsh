'桌面上手引导的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','所有样式']

样式模块='桌面上手引导'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.page{{ {样式({
    变量('page-padding'):'clamp(40px, 8.333vw, 120px)',
    '定位':'relative','宽度':'100%','高度':'100%','最小高度':f'480{像素}',
    '颜色':变量('dsw-alias-label-primary'),'溢出':'hidden',
    '动画':f'{样式模块}-pageEnter {100*毫秒} ease-out',
})} }}

{前缀}.blurred{{ {样式({'滤镜':变量('dsw-mask-blur')})} }}

@keyframes {样式模块}-pageEnter{{
    from{{ {样式({'不透明度':0})} }}
    to{{ {样式({'不透明度':1})} }}
}}

{前缀}.loading{{ {样式({
    '显示':'grid','项目简写对齐':'center','高度':'100%',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.content{{ {样式({
    '定位':'absolute','上':'50%','左':'50%',
    '宽度':'min(calc(100% - 2 * var(--page-padding)), 1200px)',
    '变换':'translate(-50%, -50%)',
})} }}

{前缀}.copy h1{{ {样式({
    '外边距':0,'字号':f'28{像素}','行高':f'48{像素}','字重':300,'轮廓':'none',
})} }}

html[data-platform='darwin'] {前缀}.copy h1{{ {样式({
    '-webkit-app-region':'initial',
})} }}

{前缀}.brand{{ {样式({
    '字体族':变量('dsw-font-family-brand'),'字号':'inherit','字重':500,
    '字体风格':'normal','空白':'nowrap',
})} }}

{前缀}.page:lang(en) {前缀}.copy h1{{ {样式({
    '字体族':变量('dsw-font-family-brand'),'字重':300,
})} }}

{前缀}.page:lang(en) :is({前缀}.heroDescription, {前缀}.subtitle, {前缀}.cardTitle, {前缀}.cardDescription){{ {样式({
    '字体族':变量('dsw-font-family-brand'),
})} }}

{前缀}.heroDescription{{ {样式({
    '外边距':f'24{像素} 0 0','字号':f'16{像素}','行高':f'28{像素}','字重':300,
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.welcome{{ {样式({
    '最大宽度':f'2200{像素}','宽度':'100%','高度':'100%',
})} }}

{前缀}.welcome {前缀}.copy{{ {样式({
    '定位':'absolute','上':'50%',
    '左':'clamp(64px, calc(41.667vw - 300px), 200px)',
    '宽度':f'520{像素}','变换':'translateY(-50%)','层叠顺序':1,
})} }}

{前缀}.start{{ {样式({
    '显示':'flex','宽度':f'240{像素}','外边距':f'60{像素} 0 0',
})} }}

{前缀}.welcomeIllustration{{ {样式({
    '定位':'absolute',
    '左':'min(calc(41.667vw + 112.5px), 712.5px)',
    '上':'clamp(32px, calc(31.608vh - 157.65px), 133.145px)',
    '宽度':f'1247{像素}','高度':f'822{像素}','指针事件':'none',
})} }}

{前缀}.welcomeArtwork{{ {样式({
    '定位':'absolute','左':f'-67{像素}','上':f'-40{像素}',
    '宽度':f'1331{像素}','高度':'auto',
})} }}

{前缀}.illustration img{{ {样式({
    '显示':'block','宽度':'100%','高度':'auto',
})} }}

{前缀}.illustration {前缀}.darkIllustration{{ {样式({'显示':'none'})} }}

body[data-ds-dark-theme] {前缀}.lightIllustration{{ {样式({'显示':'none'})} }}

body[data-ds-dark-theme] {前缀}.darkIllustration{{ {样式({'显示':'block'})} }}

{前缀}.credit{{ {样式({
    '显示':'grid',
    '网格列模板':'minmax(0, 594px) minmax(0, 400px)',
    '主轴对齐':'center','交叉轴对齐':'center',
    '间距':'clamp(32px, calc((100vw - 994px) / 3), 164px)',
    '最大宽度':f'1196{像素}',
    '变换':'translate(-50%, calc(-50% - 5px))',
})} }}

{前缀}.creditIllustration{{ {样式({
    '宽度':'100%','高度':'auto','宽高比':'594 / 509','对象适应':'contain',
})} }}

{前缀}.credit {前缀}.copy{{ {样式({'最大宽度':f'400{像素}'})} }}

{前缀}.creditActions{{ {样式({
    '显示':'flex','间距':f'24{像素}','上外边距':f'60{像素}',
})} }}

{前缀}.creditActions > button{{ {样式({
    '弹性':1,'最大宽度':f'160{像素}',
})} }}

{前缀}.creditActions {前缀}.laterAction{{ {样式({
    '背景':变量('dsw-alias-onboarding-secondary-fill'),
})} }}

{前缀}.creditActions {前缀}.laterAction:hover:not(:disabled){{ {样式({
    '背景':'linear-gradient(var(--dsw-alias-interactive-bg-hover), var(--dsw-alias-interactive-bg-hover)), var(--dsw-alias-onboarding-secondary-fill)',
})} }}

{前缀}.page button{{ {样式({
    '过渡':f'background-color {120*毫秒} ease, color {120*毫秒} ease, opacity {120*毫秒} ease',
})} }}

{前缀}.purpose,{前缀}.process{{ {样式({
    '显示':'flex','弹性方向':'column','交叉轴对齐':'center','间距':f'48{像素}',
    '上':'calc(50% - 188.5px)','变换':'translateX(-50%)',
})} }}

{前缀}.purpose{{ {样式({'最大宽度':f'843{像素}'})} }}

{前缀}.process{{ {样式({'最大宽度':f'1130{像素}'})} }}

{前缀}.purpose {前缀}.copy,{前缀}.process {前缀}.copy{{ {样式({'文本对齐':'center'})} }}

{前缀}.purpose {前缀}.copy h1,{前缀}.process {前缀}.copy h1{{ {样式({
    '字号':f'28{像素}','行高':f'39{像素}',
})} }}

{前缀}.purpose {前缀}.brand{{ {样式({'行高':0})} }}

{前缀}.subtitle{{ {样式({
    '外边距':f'16{像素} 0 0','字号':f'16{像素}','行高':f'22{像素}','字重':300,
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.purposeCards,{前缀}.processCards{{ {样式({
    '显示':'grid','宽度':'100%','间距':f'16{像素}','交叉轴对齐':'stretch',
})} }}

{前缀}.purposeCards{{ {样式({
    '网格列模板':'repeat(2, minmax(0, 1fr))','间距':f'17{像素}',
})} }}

{前缀}.processCards{{ {样式({
    '网格列模板':'repeat(3, minmax(0, 1fr))','最小高度':f'225{像素}',
    '内边距块':f'1.5{像素}','盒模型':'border-box',
})} }}

{前缀}.card{{ {样式({
    '-webkit-app-region':'no-drag',
    变量('card-border-stops'):变量('dsw-gradient-onboarding-blue-stops'),
    '定位':'relative','显示':'flex','弹性方向':'column','交叉轴对齐':'flex-start',
    '盒模型':'border-box','最小宽度':'0','最小高度':f'222{像素}',
    '内边距':f'48.5{像素} 32.5{像素} 64.5{像素}','边框':0,
    '边框圆角':f'32{像素}',
    '背景':变量('dsw-alias-onboarding-card-fill'),
    '盒阴影':'8px 8px 24px color-mix(in srgb, var(--dsw-alias-onboarding-accent) 8%, transparent), 4px 4px 12px color-mix(in srgb, var(--dsw-alias-onboarding-accent) 4%, transparent)',
    '颜色':'inherit','字体':'inherit','文本对齐':'left','光标':'pointer',
    '背景滤镜':'blur(32.609px)',
    '过渡':f'background-color {120*毫秒} ease',
})} }}

{前缀}.card::before,{前缀}.card::after{{ {样式({
    '内容':"''",'定位':'absolute','内嵌':0,'边框圆角':'inherit',
    '指针事件':'none',
    '过渡':f'opacity {120*毫秒} ease, border-color {120*毫秒} ease',
})} }}

{前缀}.card::before{{ {样式({
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
})} }}

{前缀}.card::after{{ {样式({
    '内边距':f'2{像素}',
    '背景':'conic-gradient(from var(--dsh-onboarding-border-angle), var(--card-border-stops))',
    '遮罩':'linear-gradient(#fff 0 0) content-box, linear-gradient(#fff 0 0)',
    '遮罩合成':'exclude','不透明度':0,
})} }}

{前缀}.card:hover::before{{ {样式({
    '边框颜色':变量('dsw-alias-border-l4'),
})} }}

{前缀}.card:hover::after{{ {样式({'不透明度':0.35})} }}

{前缀}.selected::before{{ {样式({'不透明度':0})} }}

{前缀}.selected::after,{前缀}.selected:hover::after{{ {样式({'不透明度':1})} }}

{前缀}.selected::after{{ {样式({
    '动画':f'{样式模块}-borderSweep 14s linear infinite',
})} }}

{前缀}.officeCard,{前缀}.card[data-process='compact']{{ {样式({
    变量('card-border-stops'):变量('dsw-gradient-onboarding-violet-stops'),
})} }}

{前缀}.card[data-process='detailed']{{ {样式({
    变量('card-border-stops'):变量('dsw-gradient-onboarding-cyan-stops'),
})} }}

@property --dsh-onboarding-border-angle{{
    syntax: '<angle>';
    inherits: false;
    initial-value: 90deg;
}}

@keyframes {样式模块}-borderSweep{{
    from{{ --dsh-onboarding-border-angle: 90deg; }}
    to{{ --dsh-onboarding-border-angle: 450deg; }}
}}

{前缀}.card:focus-visible,html:not([data-input-modality='pointer']) {前缀}.card:has(:focus-visible){{ {样式({
    '轮廓':'2px solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'5{像素}',
})} }}

{前缀}.card[aria-disabled='true']{{ {样式({'光标':'wait'})} }}

{前缀}.cardTop{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'space-between',
    '间距':f'12{像素}','宽度':'100%','高度':f'40{像素}','下外边距':f'12{像素}',
})} }}

{前缀}.cardCheckbox{{ {样式({'定位':'static'})} }}

{前缀}.card {前缀}.cardCheckbox input:focus-visible,{前缀}.card {前缀}.cardCheckbox input:focus-visible + span{{ {样式({
    '轮廓':'none',
})} }}

{前缀}.cardCheckbox::after{{ {样式({
    '内容':"''",'定位':'absolute','内嵌':0,'层叠顺序':1,'光标':'pointer',
})} }}

{前缀}.fileIcons{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':'clamp(2px, 0.56vw, 8px)',
})} }}

{前缀}.fileIcons > svg{{ {样式({
    '弹性':'none','变换原点':'left center',
})} }}

{前缀}.iconsEntering > svg{{ {样式({
    '动画':f'{样式模块}-iconEnter var(--ds-transition-duration) var(--ds-ease-in-out) both',
})} }}

{前缀}.iconsEntering > svg:nth-child(2){{ {样式({'动画延迟':f'{30*毫秒}'})} }}
{前缀}.iconsEntering > svg:nth-child(3){{ {样式({'动画延迟':f'{50*毫秒}'})} }}
{前缀}.iconsEntering > svg:nth-child(4){{ {样式({'动画延迟':f'{62*毫秒}'})} }}
{前缀}.iconsEntering > svg:nth-child(5){{ {样式({'动画延迟':f'{70*毫秒}'})} }}

@keyframes {样式模块}-iconEnter{{
    from{{ {样式({'不透明度':0,'变换':'scale(0.8)'})} }}
    to{{ {样式({'不透明度':1,'变换':'scale(1)'})} }}
}}

{前缀}.cardTitle{{ {样式({
    '字号':f'20{像素}','行高':f'28{像素}','字重':400,
})} }}

{前缀}.cardDescription{{ {样式({
    '上外边距':f'8{像素}','字号':f'15{像素}','行高':f'21{像素}','字重':300,
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.processIcon{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'40{像素}','高度':f'40{像素}','下外边距':f'12{像素}',
})} }}

{前缀}.primaryAction{{ {样式({
    '定位':'absolute','上':'100%','宽度':'100%','最小高度':f'44{像素}',
    '显示':'flex','主轴对齐':'center','上外边距':f'100{像素}',
})} }}

{前缀}.primaryAction > button{{ {样式({'宽度':'min(240px, 100%)'})} }}

{前缀}.primaryAction > button[aria-disabled='true']{{ {样式({'光标':'wait'})} }}

{前缀}.navigation{{ {样式({
    '指针事件':'none','定位':'absolute',
    '下':'clamp(24px, 7.61vh, 70px)','左':'50%',
    '宽度':'min(calc(100% - 2 * var(--page-padding)), 1200px)',
    '变换':'translateX(-50%)','显示':'flex','主轴对齐':'space-between',
})} }}

{前缀}.navigation button{{ {样式({
    '指针事件':'auto','显示':'flex','交叉轴对齐':'center','间距':f'20{像素}',
    '内边距':0,'边框':0,'背景':'transparent',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字体':'inherit','字号':f'16{像素}','字重':300,'行高':f'32{像素}',
    '光标':'pointer',
})} }}

{前缀}.navigation button:focus-visible{{ {样式({
    '轮廓':'2px solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'5{像素}',
})} }}

{前缀}.navigation button:hover:not(:disabled){{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.backIcon{{ {样式({
    '宽度':f'17{像素}','高度':f'14{像素}','弹性':'none',
    '背景':'currentColor','遮罩尺寸':'contain','遮罩重复':'no-repeat',
    '遮罩位置':'center',
})} }}

{前缀}.status{{ {样式({
    '定位':'absolute','左':'50%','下':f'12{像素}','变换':'translateX(-50%)',
    '字号':f'14{像素}','行高':f'22{像素}',
})} }}

{前缀}.confirmation{{ {样式({
    '内边距':f'22{像素} 24{像素} 0','颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.confirmationHeading{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'space-between',
    '间距':f'8{像素}','下外边距':f'12{像素}',
})} }}

{前缀}.confirmation h2{{ {样式({
    '外边距':0,'字号':f'16{像素}','行高':f'24{像素}','字重':500,
})} }}

{前缀}.confirmationClose{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'center','弹性':'none',
    '宽度':f'28{像素}','高度':f'28{像素}','边框':0,'边框圆角':f'28{像素}',
    '背景':'transparent','颜色':变量('dsw-alias-label-secondary'),
    '光标':'pointer',
})} }}

{前缀}.confirmationClose:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.confirmation p{{ {样式({
    '外边距':0,'字号':f'14{像素}','行高':f'22{像素}',
})} }}

{前缀}.confirmationActions{{ {样式({
    '显示':'flex','主轴对齐':'flex-end','间距':f'8{像素}','上外边距':f'20{像素}',
})} }}

{前缀}.dialogButton{{ {样式({
    '边框圆角':f'12{像素}','字体族':变量('dsw-font-family'),'字重':500,
})} }}

{前缀}.dialogButton:first-child{{ {样式({'字重':400})} }}

@media (max-height: 760px){{
    {前缀}.purpose,{前缀}.process{{ {样式({'上':'calc(50% - 180px)'})} }}
    {前缀}.purpose {前缀}.copy h1,{前缀}.process {前缀}.copy h1{{ {样式({
        '字号':f'28{像素}','行高':f'39{像素}',
    })} }}
    {前缀}.subtitle{{ {样式({'上外边距':f'16{像素}','行高':f'21{像素}'})} }}
    {前缀}.card{{ {样式({
        '内边距':f'24.5{像素} 32.5{像素} 32.5{像素}','最小高度':f'187{像素}',
    })} }}
    {前缀}.processCards{{ {样式({'最小高度':0,'内边距块':0})} }}
    {前缀}.primaryAction{{ {样式({'上外边距':f'40{像素}'})} }}
    {前缀}.creditActions{{ {样式({'上外边距':f'32{像素}'})} }}
}}

@media (max-width: 1200px){{
    {前缀}.welcomeIllustration{{ {样式({'左':'calc(73.333vw - 267.5px)'})} }}
}}

@media (min-height: 920px){{
    {前缀}.welcomeIllustration{{ {样式({'上':'calc(50% - 326.855px)'})} }}
}}

@media (max-width: 1100px){{
    {前缀}.page{{ {样式({变量('page-padding'):f'40{像素}'})} }}
    {前缀}.copy h1{{ {样式({'字号':f'26{像素}','行高':f'40{像素}'})} }}
    {前缀}.heroDescription{{ {样式({'字号':f'16{像素}','行高':f'28{像素}'})} }}
    {前缀}.welcome {前缀}.copy h1{{ {样式({'字号':f'28{像素}','行高':f'48{像素}'})} }}
    {前缀}.fileIcons{{ {样式({'间距':f'3{像素}'})} }}
}}

@media (max-height: 560px){{
    {前缀}.page{{ {样式({'溢出':'auto'})} }}
}}

@media (prefers-reduced-motion: reduce){{
    {前缀}.page button,{前缀}.card,{前缀}.card::before,{前缀}.card::after{{ {样式({
        '过渡':'none',
    })} }}
    {前缀}.page,{前缀}.fileIcons > svg,{前缀}.selected::after{{ {样式({
        '动画':'none',
    })} }}
}}

{前缀}.page {前缀}.action{{ {样式({
    '高度':f'44{像素}','边框圆角':f'12{像素}','内边距':f'0 24{像素}',
    '字体族':变量('dsw-font-family'),'字号':f'14{像素}','字重':500,
    '行高':f'22{像素}',
})} }}

{前缀}.page {前缀}.action:focus-visible{{ {样式({
    '轮廓':'2px solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'3{像素}',
})} }}

{前缀}.page:lang(en) {前缀}.navigation button{{ {样式({
    '字体族':变量('dsw-font-family-brand'),
})} }}

{前缀}.cardCheckbox input{{ {样式({
    '定位':'absolute','宽度':f'24{像素}','高度':f'24{像素}','外边距':0,'不透明度':0,
})} }}

{前缀}.indicator{{ {样式({
    '盒模型':'border-box','显示':'inline-flex','弹性':'none',
    '交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'24{像素}','高度':f'24{像素}',
    '边框':f'2{像素} solid var(--dsw-alias-onboarding-checkbox-border)',
    '边框圆角':f'6{像素}','背景':'transparent',
    '颜色':变量('dsw-alias-label-primary-foreground'),
    '指针事件':'none',
})} }}

{前缀}.indicator svg{{ {样式({'可见性':'hidden'})} }}

{前缀}.cardCheckbox input:checked + {前缀}.indicator{{ {样式({
    '边框颜色':变量('dsw-alias-brand-primary'),
    '背景':变量('dsw-alias-brand-primary'),
})} }}

{前缀}.cardCheckbox input:checked + {前缀}.indicator svg{{ {样式({
    '可见性':'visible',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'桌面上手引导样式',
}]
