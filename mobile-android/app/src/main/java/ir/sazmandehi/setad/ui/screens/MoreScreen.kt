package ir.sazmandehi.setad.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import ir.sazmandehi.setad.data.Session
import ir.sazmandehi.setad.ui.*
import ir.sazmandehi.setad.ui.theme.*

/** بیشتر — پروفایل، دسترسی‌های نقش، تنظیم سرور، درباره و خروج */
@Composable
fun MoreScreen(onLogout: () -> Unit, onOpenRequest: (Int) -> Unit) {
    val user = Session.user
    var showServerEdit by remember { mutableStateOf(false) }
    var server by remember { mutableStateOf(Session.serverUrl) }

    Column(
        Modifier
            .fillMaxSize()
            .background(bgSurface())
            .verticalScroll(rememberScrollState()),
    ) {
        GradientHeader("بیشتر", subtitle = "پروفایل، تنظیمات و دسترسی‌های شما")

        Spacer(Modifier.height(14.dp))
        Column(Modifier.padding(horizontal = 14.dp), verticalArrangement = Arrangement.spacedBy(11.dp)) {

            // پروفایل
            Row(
                Modifier
                    .fillMaxWidth()
                    .background(cardSurface(), RoundedCornerShape(17.dp))
                    .border(1.dp, cardBorder(), RoundedCornerShape(17.dp))
                    .padding(14.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Box(
                    Modifier
                        .size(52.dp)
                        .background(Brush.linearGradient(listOf(AuroraPrimaryDark, AuroraPink)), RoundedCornerShape(17.dp)),
                    contentAlignment = Alignment.Center,
                ) {
                    Text((user?.fullName ?: "?").trim().take(1), color = Color.White, fontWeight = FontWeight.ExtraBold, fontSize = 20.sp)
                }
                Spacer(Modifier.width(12.dp))
                Column {
                    Text(user?.fullName.orEmpty(), fontWeight = FontWeight.Bold, fontSize = 15.sp)
                    Text(user?.roleLabel.orEmpty(), color = AuroraPrimary, fontSize = 12.sp, fontWeight = FontWeight.Bold)
                    Text(user?.orgName ?: "سطح هلدینگ", color = mutedText(), fontSize = 11.5.sp)
                }
            }

            // دسترسی‌های نقش
            AuroraCard {
                Text("دسترسی‌های فعال شما", style = MaterialTheme.typography.titleMedium)
                Spacer(Modifier.height(7.dp))
                val role = user?.role.orEmpty()
                listOf(
                    "کارتابل و اقدامات در انتظار" to true,
                    "مشاهده و پیگیری درخواست‌ها" to true,
                    "ثبت درخواست جذب جدید" to (role == "COMPANY"),
                    "بررسی کمیته جذب (گروه)" to (role in listOf("GROUP", "ADMIN")),
                    "صدور مجوز جذب و قرار رسمی (ستاد)" to (role in listOf("HQ_HR", "ADMIN")),
                    "فرآیند کارمندیابی TCG" to (role in listOf("TCG", "ADMIN")),
                    "سنجش صلاحیت حراستی" to (role in listOf("SECURITY", "ADMIN")),
                    "سنجش صلاحیت گزینشی" to (role in listOf("SELECTION", "ADMIN")),
                    "گزارش‌های مدیریتی" to (role in listOf("GROUP", "HQ_HR", "ADMIN", "TCG")),
                    "منابع انسانی تشکیلات" to (role in listOf("COMPANY", "GROUP", "HQ_HR", "ADMIN")),
                ).forEach { (label, ok) ->
                    Row(Modifier.padding(vertical = 3.dp), verticalAlignment = Alignment.CenterVertically) {
                        Text(if (ok) "✅" else "🔒", fontSize = 13.sp)
                        Spacer(Modifier.width(8.dp))
                        Text(label, fontSize = 12.5.sp, color = if (ok) MaterialTheme.colorScheme.onSurface else mutedText())
                    }
                }
            }

            // تنظیم سرور
            AuroraCard {
                Text("تنظیمات سرور", style = MaterialTheme.typography.titleMedium)
                Spacer(Modifier.height(6.dp))
                Text("آدرس فعلی: $server", fontSize = 12.sp, color = AuroraBlue, fontWeight = FontWeight.Bold)
                Text("پیش‌فرض سامانه: ${Session.DEFAULT_SERVER}", fontSize = 11.sp, color = mutedText())
                Text(
                    if (showServerEdit) "بستن ▲" else "ویرایش آدرس سرور ▼",
                    fontSize = 12.sp, color = AuroraBlue, fontWeight = FontWeight.Bold,
                    modifier = Modifier.padding(top = 8.dp).clickable { showServerEdit = !showServerEdit },
                )
                if (showServerEdit) {
                    Spacer(Modifier.height(8.dp))
                    OutlinedField(server, { server = it }, "آدرس سرور", hint = Session.DEFAULT_SERVER)
                    Text(
                        "پس از تغییر، از سامانه خارج شده و دوباره وارد شوید.",
                        fontSize = 10.5.sp, color = mutedText(),
                    )
                    Spacer(Modifier.height(9.dp))
                    GradientButton("💾 ذخیره آدرس سرور", {
                        Session.serverUrl = server
                        showServerEdit = false
                    })
                }
            }

            // درباره
            AuroraCard {
                Text("درباره سامانه", style = MaterialTheme.typography.titleMedium)
                Spacer(Modifier.height(6.dp))
                Text(
                    "سامانه مدیریت یکپارچه جذب و جایگزینی کارکنان — نسخه اندروید نیتیو ۱.۰.۰\n" +
                        "فرآیند ۱۱ گامی بر اساس بخشنامه، از مکاتبه شرکت تا صدور قرار رسمی و تبادل با سامانه‌های منابع انسانی.",
                    fontSize = 12.sp, color = mutedText(), lineHeight = 20.sp,
                )
            }

            GradientButton("🚪 خروج از حساب", { onLogout() })
            Spacer(Modifier.height(24.dp))
        }
    }
}
