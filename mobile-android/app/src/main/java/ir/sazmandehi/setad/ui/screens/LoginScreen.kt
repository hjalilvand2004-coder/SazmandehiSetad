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
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.foundation.text.KeyboardOptions
import ir.sazmandehi.setad.data.Api
import ir.sazmandehi.setad.data.LoginRequest
import ir.sazmandehi.setad.data.Session
import ir.sazmandehi.setad.ui.*
import ir.sazmandehi.setad.ui.theme.*
import kotlinx.coroutines.launch

/** صفحه ورود — آدرس سرور پیش‌فرض تنظیم شده + ورود سریع با نقش‌های نمونه */
@Composable
fun LoginScreen(onSuccess: () -> Unit) {
    var username by remember { mutableStateOf("") }
    var password by remember { mutableStateOf("") }
    var showServer by remember { mutableStateOf(false) }
    var server by remember { mutableStateOf(Session.serverUrl) }
    var error by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    val scope = rememberCoroutineScope()

    fun doLogin() {
        if (username.isBlank() || password.isBlank()) {
            error = "نام کاربری و رمز عبور الزامی است"
            return
        }
        busy = true; error = ""
        scope.launch {
            try {
                Session.serverUrl = server
                val res = Api.client().login(LoginRequest(username.trim(), password))
                Session.token = res.token
                Session.user = res.user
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
            .verticalScroll(rememberScrollState())
            .padding(horizontal = 24.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Spacer(Modifier.height(56.dp))
        Box(
            Modifier
                .size(88.dp)
                .background(
                    Brush.linearGradient(listOf(AuroraPrimaryDark, AuroraPrimary, AuroraPink)),
                    RoundedCornerShape(26.dp),
                ),
            contentAlignment = Alignment.Center,
        ) {
            Text("🧑‍💼", fontSize = 40.sp)
        }
        Spacer(Modifier.height(16.dp))
        Text("سامانه جذب کارکنان ستاد", style = MaterialTheme.typography.headlineMedium, color = MaterialTheme.colorScheme.onBackground)
        Text("نسخه اندروید نیتیو — اتصال به سرور مرکزی", fontSize = 12.5.sp, color = mutedText())
        Spacer(Modifier.height(26.dp))

        AuroraCard {
            OutlinedField(username, { username = it }, "نام کاربری", hint = "مثلاً company", leading = { Text("👤", fontSize = 15.sp) })
            Spacer(Modifier.height(12.dp))
            OutlinedField(
                password, { password = it }, "رمز عبور",
                visualTransformation = PasswordVisualTransformation(),
            )
            Spacer(Modifier.height(12.dp))
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("⚙️ تنظیمات سرور", fontSize = 12.sp, color = mutedText(), modifier = Modifier.clickable { showServer = !showServer })
                Spacer(Modifier.weight(1f))
                Text("سرور: ${server.removePrefix("http://").removePrefix("https://")}", fontSize = 11.sp, color = AuroraBlue, maxLines = 1)
            }
            if (showServer) {
                Spacer(Modifier.height(10.dp))
                OutlinedField(server, { server = it }, "آدرس سرور", hint = Session.DEFAULT_SERVER)
                Text(
                    "پیش‌فرض: ${Session.DEFAULT_SERVER} — تغییر فقط در صورت استقرار روی سرور دیگر",
                    fontSize = 10.5.sp, color = mutedText(), modifier = Modifier.padding(top = 6.dp),
                )
            }
            Spacer(Modifier.height(16.dp))
            NoteBar(error, isError = true)
            if (error.isNotBlank()) Spacer(Modifier.height(10.dp))
            GradientButton(if (busy) "در حال ورود..." else "ورود به سامانه", ::doLogin, enabled = !busy)
        }

        Spacer(Modifier.height(20.dp))
        Text("ورود سریع با نقش‌های نمونه (رمز همه: ۱۲۳۴۵۶)", fontSize = 12.sp, color = mutedText(), fontWeight = FontWeight.Bold)
        Spacer(Modifier.height(10.dp))
        Session.demoAccounts.chunked(3).forEach { rowChunks ->
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                rowChunks.forEach { (u, label, emoji) ->
                    Column(
                        Modifier
                            .weight(1f)
                            .background(cardSurface(), RoundedCornerShape(13.dp))
                            .border(1.dp, cardBorder(), RoundedCornerShape(13.dp))
                            .clickable {
                                username = u
                                password = "123456"
                                error = ""
                            }
                            .padding(vertical = 10.dp),
                        horizontalAlignment = Alignment.CenterHorizontally,
                    ) {
                        Text(emoji, fontSize = 17.sp)
                        Text(label, fontSize = 10.sp, color = mutedText(), maxLines = 1)
                    }
                }
                repeat(3 - rowChunks.size) { Spacer(Modifier.weight(1f)) }
            }
            Spacer(Modifier.height(8.dp))
        }
        Spacer(Modifier.height(30.dp))
    }
}
