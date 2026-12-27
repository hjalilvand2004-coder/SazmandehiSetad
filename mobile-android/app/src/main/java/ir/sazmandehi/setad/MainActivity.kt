package ir.sazmandehi.setad

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.navigation.NavHostController
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import ir.sazmandehi.setad.data.Session
import ir.sazmandehi.setad.ui.screens.*
import ir.sazmandehi.setad.ui.theme.SazmandehiTheme

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        Session.init(applicationContext)
        setContent {
            SazmandehiTheme {
                AppRoot()
            }
        }
    }
}

@Composable
fun AppRoot() {
    var loggedIn by remember { mutableStateOf(Session.isLogged_in) }
    val nav = rememberNavController()

    if (!loggedIn) {
        LoginScreen(onSuccess = { loggedIn = true })
        return
    }

    NavHost(navController = nav, startDestination = "main") {
        composable("main") {
            MainScaffold(
                onOpenRequest = { id -> nav.navigate("detail/$id") },
                onNewRequest = { nav.navigate("new") },
                onLogout = {
                    Session.logout()
                    loggedIn = false
                },
            )
        }
        composable("detail/{id}") { entry ->
            val id = entry.arguments?.getString("id")?.toIntOrNull() ?: return@composable
            RequestDetailScreen(id = id, onBack = { nav.popBackStack() })
        }
        composable("new") {
            NewRequestScreen(onBack = { nav.popBackStack() }, onSaved = { nav.popBackStack() })
        }
    }
}

/** کانتینر اصلی با ناوبری پایین نقش‌محور */
@Composable
fun MainScaffold(onOpenRequest: (Int) -> Unit, onNewRequest: () -> Unit, onLogout: () -> Unit) {
    val user = Session.user
    val role = user?.role ?: ""
    val isCompany = role == "COMPANY"
    val hrAllowed = role in listOf("COMPANY", "GROUP", "HQ_HR", "ADMIN")
    val reportsAllowed = role in listOf("GROUP", "HQ_HR", "ADMIN", "TCG")

    val tabs = buildList {
        add(TabItem("dashboard", "کارتابل", "🏠"))
        add(TabItem("requests", "درخواست‌ها", "📋"))
        if (reportsAllowed) add(TabItem("reports", "گزارش‌ها", "📊"))
        if (hrAllowed) add(TabItem("hr", "منابع انسانی", "👥"))
        add(TabItem("more", "بیشتر", "⚙️"))
    }

    var current by remember { mutableStateOf("dashboard") }
    var refreshKey by remember { mutableIntStateOf(0) }

    Column(Modifier.fillMaxSize()) {
        Box(Modifier.weight(1f)) {
            when (current) {
                "dashboard" -> DashboardScreen(refreshKey, onOpenRequest = onOpenRequest)
                "requests" -> RequestsScreen(
                    refreshKey,
                    isCompany,
                    onOpenRequest = onOpenRequest,
                    onNewRequest = onNewRequest,
                )
                "reports" -> ReportsScreen()
                "hr" -> HrScreen()
                "more" -> MoreScreen(onLogout = onLogout, onOpenRequest = onOpenRequest)
            }
        }
        BottomNav(tabs, current, isCompany) { current = it; refreshKey++ }
    }
}

data class TabItem(val route: String, val label: String, val emoji: String)

/** ناوبری پایین با نشانگر گرادیان روی تب فعال */
@Composable
fun BottomNav(tabs: List<TabItem>, current: String, isCompany: Boolean, onSelect: (String) -> Unit) {
    Row(
        Modifier
            .fillMaxWidth()
            .height(64.dp)
            .background(ir.sazmandehi.setad.ui.theme.cardSurface()),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        tabs.forEach { tab ->
            val selected = tab.route == current
            Column(
                Modifier
                    .weight(1f)
                    .fillMaxHeight()
                    .clickable { onSelect(tab.route) },
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.Center,
            ) {
                Box(
                    Modifier
                        .width(26.dp)
                        .height(3.5.dp)
                        .background(
                            if (selected) androidx.compose.ui.graphics.Brush.horizontalGradient(
                                listOf(ir.sazmandehi.setad.ui.theme.AuroraPrimaryDark, ir.sazmandehi.setad.ui.theme.AuroraPink)
                            ) else androidx.compose.ui.graphics.Brush.horizontalGradient(listOf(Color.Transparent, Color.Transparent)),
                            androidx.compose.foundation.shape.RoundedCornerShape(99.dp),
                        ),
                )
                Text(tab.emoji, fontSize = 19.sp)
                Text(
                    tab.label,
                    fontSize = 10.sp,
                    fontWeight = FontWeight.Bold,
                    color = if (selected) ir.sazmandehi.setad.ui.theme.AuroraPrimary else ir.sazmandehi.setad.ui.theme.mutedText(),
                    maxLines = 1,
                )
            }
        }
    }
}
