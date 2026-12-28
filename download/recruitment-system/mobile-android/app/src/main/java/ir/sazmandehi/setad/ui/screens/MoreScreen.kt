package ir.sazmandehi.setad.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import ir.sazmandehi.setad.data.Session
import ir.sazmandehi.setad.ui.*
import ir.sazmandehi.setad.ui.theme.*

/** بیشتر — پروفایل، تنظیمات سرور، دسترسی‌ها و خروج */
@Composable
fun MoreScreen(onLogout: () -> Unit, onOpenRequest: (Int) -> Unit) {
    var showServerEdit by remember { mutableStateOf(false) }
    var server by remember { mutableStateOf(Session.serverUrl) }
    val user = Session.user

    Column(
        Modifier
            .fillMaxSize()
            .background(bgSurface())
            .verticalScroll(rememberScrollState()),
    ) {
        GradientHeader("بیشتر", subtitle = "پروفایل، تنظیمات و دسترسی‌های شما")
        Spacer(Modifier.height(12.dp))
        Column(Modifier.padding(horizontal = 14.dp), verticalArrangement = Arrangement.spacedBy(11.dp)) {
            AuroraCard {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Box(
                        Modifier
                            .size(44.dp)
                            .background(
                                androidx.compose.ui.graphics.Brush.linearGradient(listOf(AuroraPrimaryDark, AuroraPink)),
                                androidx.compose.foundation.shape.RoundedCornerShape(14.dp),
                            ),
                        contentAlignment = Alignment.Center,
                    ) {
                        Text(
                            (user?.fullName.orEmpty().trim().ifBlank { "?" }).take(1),
                            color = androidx.compose.ui.graphics.Color.White,
                            fontWeight = FontWeight.ExtraBold, fontSize = 18.sp,
                        )
                    }
                    Spacer(Modifier.width(10.dp))
                    Column(Modifier.weight(1f)) {
                        Text(user?.fullName.orEmpty().ifBlank { "کاربر" }, fontWeight = FontWeight.Bold, fontSize = 14.sp)
                        Text(user?.roleLabel.orEmpty().ifBlank { user?.role.orEmpty() }, fontSize = 11.5.sp, color = mutedText())
                        user?.orgName?.takeIf { it.isNotBlank() }?.let {
                            Text("🏢 $it", fontSize = 11.sp, color = AuroraBlue)
                        }
                    }
                }
            }

            AuroraCard {
                Text("🌐 آدرس سرور", fontWeight = FontWeight.Bold, fontSize = 12.5.sp, color = AuroraPrimary)
                Spacer(Modifier.height(6.dp))
                if (showServerEdit) {
                    OutlinedField(server, { server = it }, "آدرس", hint = "http://188.212.96.235:8069")
                    Spacer(Modifier.height(8.dp))
                    GradientButton("💾 ذخیره آدرس سرور", {
                        Session.serverUrl = server
                        showServerEdit = false
                    })
                } else {
                    Text(
                        Session.serverUrl,
                        fontSize = 12.sp, color = AuroraBlue,
                        modifier = Modifier
                            .fillMaxWidth()
                            .clickable { showServerEdit = true }
                            .padding(vertical = 4.dp),
                    )
                    Text("برای تغییر لمس کنید", fontSize = 10.sp, color = mutedText())
                }
            }

            AuroraCard {
                Text("🔑 دسترسی‌های فعال شما", fontWeight = FontWeight.Bold, fontSize = 12.5.sp)
                Spacer(Modifier.height(7.dp))
                val role = user?.role.orEmpty()
                listOf(
                    "کارتابل و اقدامات در انتظار" to true,
                    "مشاهده و پیگیری درخواست‌ها" to true,
                    "ثبت درخواست جذب جدید" to (role == "COMPANY"),
                    "گزارش‌های مدیریتی" to listOf("GROUP", "HQ_HR", "ADMIN", "TCG").contains(role),
                    "منابع انسانی و تشکیلات" to listOf("COMPANY", "GROUP", "HQ_HR", "ADMIN").contains(role),
                ).forEach { (label, has) ->
                    Text(
                        "${if (has) "✅" else "➖"} $label",
                        fontSize = 12.sp,
                        color = if (has) MaterialTheme.colorScheme.onSurface else mutedText(),
                        modifier = Modifier.padding(vertical = 3.dp),
                    )
                }
                Text("سطح دسترسی: ${if (role == "COMPANY") "شرکت زیرمجموعه" else "سطح هلدینگ"}", fontSize = 11.sp, color = mutedText())
            }

            GradientButton("🚪 خروج از حساب", {
                Session.logout()
                onLogout()
            })
            Spacer(Modifier.height(24.dp))
        }
    }
}
