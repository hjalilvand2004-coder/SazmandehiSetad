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
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import ir.sazmandehi.setad.data.Api
import ir.sazmandehi.setad.data.LoginRequest
import ir.sazmandehi.setad.data.Session
import ir.sazmandehi.setad.ui.*
import ir.sazmandehi.setad.ui.theme.*
import kotlinx.coroutines.launch

/** صفحه ورود — نقش نمونه، آدرس سرور قابل ویرایش، تم Aurora */
@Composable
fun LoginScreen(onSuccess: () -> Unit) {
    val scope = rememberCoroutineScope()
    var server by remember { mutableStateOf(Session.serverUrl) }
    var showServerEdit by remember { mutableStateOf(false) }
    var username by remember { mutableStateOf("") }
    var password by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf("") }

    fun doLogin() {
        if (username.isBlank() || password.isBlank()) return
        busy = true; error = ""
        Session.serverUrl = server
        scope.launch {
            try {
                val resp = Api.client().login(LoginRequest(username.trim(), password))
                Session.token = resp.token
                Session.user = resp.user
                onSuccess()
            } catch (e: Exception) {
                error = Api.humanError(e)
            } finally {
                busy = false
            }
        }
    }

    Column(
        Modifier
            .fillMaxSize()
            .background(bgSurface())
            .verticalScroll(rememberScrollState()),
    ) {
        Column(
            Modifier
                .fillMaxWidth()
                .background(Brush.linearGradient(listOf(AuroraPrimaryDark, AuroraPrimary, AuroraPink)))
                .padding(horizontal = 18.dp, vertical = 22.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            Text("🧑‍💼", fontSize = 34.sp)
            Spacer(Modifier.height(6.dp))
            Text(
                "سامانه هوشمند مدیریت فرآیند جذب کارکنان",
                color = Color.White, fontWeight = FontWeight.ExtraBold, fontSize = 15.sp,
            )
            Text(
                "مشاغل کارشناسی و بالاتر — نسخه موبایل",
                color = Color.White.copy(alpha = 0.85f), fontSize = 11.sp,
            )
        }
        Spacer(Modifier.height(16.dp))
        Column(Modifier.padding(horizontal = 14.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Text(
                "ورود به سامانه",
                style = MaterialTheme.typography.titleLarge,
                color = MaterialTheme.colorScheme.onBackground,
            )

            AuroraCard {
                Text("🌐 آدرس سرور", fontSize = 12.sp, color = mutedText())
                Spacer(Modifier.height(4.dp))
                if (showServerEdit) {
                    OutlinedField(server, {
                        server = it
                        Session.serverUrl = it
                    }, "مثلا http://188.212.96.235:8069")
                    Text(
                        "بستن ✕",
                        fontSize = 11.5.sp, color = AuroraBlue,
                        modifier = Modifier.padding(top = 4.dp).clickableNoRipple { showServerEdit = false },
                    )
                } else {
                    Text(
                        Session.serverUrl,
                        fontSize = 11.5.sp,
                        color = AuroraBlue,
                        modifier = Modifier
                            .fillMaxWidth()
                            .clickableNoRipple { showServerEdit = true }
                            .padding(vertical = 3.dp),
                    )
                    Text("برای تغییر لمس کنید", fontSize = 10.sp, color = mutedText())
                }
            }

            AuroraCard {
                OutlinedField(username, { username = it }, "نام کاربری", hint = "مثلا company")
                Spacer(Modifier.height(9.dp))
                OutlinedField(
                    password, { password = it }, "رمز عبور",
                    visualTransformation = PasswordVisualTransformation(),
                    keyboardOptions = androidx.compose.foundation.text.KeyboardOptions(keyboardType = KeyboardType.Password),
                )
                if (error.isNotBlank()) {
                    Spacer(Modifier.height(9.dp))
                    NoteBar(error)
                }
                Spacer(Modifier.height(12.dp))
                GradientButton(if (busy) "در حال ورود..." else "ورود به سامانه", { doLogin() }, enabled = !busy && username.isNotBlank() && password.isNotBlank())
            }

            Text(
                "حساب‌های نمونه (رمز همه: ۱۲۳۴۵۶)",
                fontSize = 12.sp, fontWeight = FontWeight.Bold, color = mutedText(),
            )
            Column(verticalArrangement = Arrangement.spacedBy(7.dp)) {
                Session.demoAccounts.forEach { (u, label, icon) ->
                    AuroraCard(
                        modifier = Modifier,
                        onClick = {
                            username = u
                            password = "123456"
                            doLogin()
                        },
                    ) {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Text(icon, fontSize = 16.sp)
                            Spacer(Modifier.width(9.dp))
                            Column(Modifier.weight(1f)) {
                                Text(label, fontWeight = FontWeight.Bold, fontSize = 13.sp)
                                Text(u, fontSize = 10.5.sp, color = mutedText())
                            }
                            Text("ورود سریع ›", fontSize = 11.sp, color = AuroraPrimary)
                        }
                    }
                }
            }
            Spacer(Modifier.height(20.dp))
        }
    }
}

/** کلیک ساده روی متون */
fun Modifier.clickableNoRipple(onClick: () -> Unit): Modifier = this.clickable { onClick() }
