package ir.sazmandehi.setad.data

import java.net.ConnectException
import java.net.UnknownHostException
import java.util.concurrent.TimeUnit
import okhttp3.OkHttpClient
import retrofit2.HttpException
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.POST
import retrofit2.http.PUT
import retrofit2.http.Path
import retrofit2.http.Query

interface ApiService {
    @POST("api/auth/login")
    suspend fun login(@Body body: LoginRequest): LoginResponse

    @GET("api/auth/me")
    suspend fun me(): UserDto

    @GET("api/dashboard")
    suspend fun dashboard(): DashboardDto

    @GET("api/requests")
    suspend fun requests(
        @Query("mine") mine: Boolean? = null,
        @Query("status") status: String? = null,
    ): List<RequestSummaryDto>

    @GET("api/requests/{id}")
    suspend fun requestDetail(@Path("id") id: Int): RequestDetailDto

    @POST("api/requests")
    suspend fun createRequest(@Body body: NewRequest): RequestDetailDto

    @POST("api/requests/{id}/submit")
    suspend fun submitRequest(@Path("id") id: Int): RequestDetailDto

    @POST("api/requests/{id}/committee-review")
    suspend fun committeeReview(@Path("id") id: Int, @Body body: CommitteeReviewBody): RequestDetailDto

    @POST("api/requests/{id}/final-committee")
    suspend fun finalCommittee(@Path("id") id: Int, @Body body: FinalCommitteeBody): RequestDetailDto

    @POST("api/requests/{id}/permit")
    suspend fun issuePermit(@Path("id") id: Int, @Body body: PermitBody): RequestDetailDto

    @POST("api/requests/{id}/hq-reject")
    suspend fun hqReject(@Path("id") id: Int, @Body body: RejectBody): RequestDetailDto

    @POST("api/requests/{id}/tcg/start")
    suspend fun tcgStart(@Path("id") id: Int, @Body body: TcgStartBody): RequestDetailDto

    @POST("api/requests/{id}/tcg/call")
    suspend fun tcgCall(@Path("id") id: Int, @Body body: CallBody): RequestDetailDto

    @POST("api/requests/{id}/tcg/submit-results")
    suspend fun submitResults(@Path("id") id: Int): RequestDetailDto

    @POST("api/requests/{id}/applicants")
    suspend fun addApplicants(@Path("id") id: Int, @Body bodies: List<ApplicantBody>): RequestDetailDto

    @PUT("api/applicants/{applicantId}")
    suspend fun updateApplicant(
        @Path("applicantId") applicantId: Int,
        @Body body: ApplicantUpdateBody,
    ): RequestDetailDto

    @POST("api/applicants/{applicantId}/security-check")
    suspend fun securityCheck(@Path("applicantId") applicantId: Int, @Body body: CheckBody): RequestDetailDto

    @POST("api/applicants/{applicantId}/selection-check")
    suspend fun selectionCheck(@Path("applicantId") applicantId: Int, @Body body: CheckBody): RequestDetailDto

    @POST("api/requests/{id}/introduce-security")
    suspend fun introduceSecurity(@Path("id") id: Int): RequestDetailDto

    @POST("api/requests/{id}/send-docs")
    suspend fun sendDocs(@Path("id") id: Int): RequestDetailDto

    @POST("api/requests/{id}/finalize")
    suspend fun finalize(@Path("id") id: Int, @Body body: FinalizeBody): RequestDetailDto

    @POST("api/requests/{id}/close")
    suspend fun closeRequest(@Path("id") id: Int, @Query("comment") comment: String = ""): RequestDetailDto

    @GET("api/org/tree")
    suspend fun orgTree(@Query("org_name") orgName: String? = null): OrgTreeDto

    @GET("api/org/summary")
    suspend fun orgSummary(@Query("org_name") orgName: String? = null): OrgSummaryDto

    @GET("api/org/employees")
    suspend fun employees(
        @Query("org_name") orgName: String? = null,
        @Query("status") status: String? = null,
        @Query("employment_type") employment: String? = null,
        @Query("q") q: String? = null,
    ): List<EmployeeDto>

    @GET("api/org/companies")
    suspend fun companies(): List<String>

    @GET("api/org/karsanji-sync")
    suspend fun karsanjiSync(): KarsanjiDto

    @GET("api/reports")
    suspend fun reportCatalog(): List<ReportCatalogItem>

    @GET("api/reports/{rid}")
    suspend fun report(@Path("rid") rid: String): ReportEnvelope
}

/** کلاینت Retrofit + پیام‌های خطای خوانا */
object Api {
    private var cached: ApiService? = null
    private var cachedBase = ""

    fun client(): ApiService {
        val base = Session.serverUrl
        cached?.let { if (cachedBase == base) return it }
        val service = Retrofit.Builder()
            .baseUrl(if (base.endsWith("/")) base else "$base/")
            .client(
                OkHttpClient.Builder()
                    .connectTimeout(15, TimeUnit.SECONDS)
                    .readTimeout(30, TimeUnit.SECONDS)
                    .addInterceptor { chain ->
                        val b = chain.request().newBuilder()
                        Session.token?.let { b.addHeader("Authorization", "Bearer $it") }
                        chain.proceed(b.build())
                    }
                    .build(),
            )
            .addConverterFactory(GsonConverterFactory.create())
            .build()
            .create(ApiService::class.java)
        cached = service
        cachedBase = base
        return service
    }

    fun humanError(e: Throwable): String = when (e) {
        is HttpException -> {
            val body = e.response()?.errorBody()?.string() ?: ""
            val detail = Regex("\"detail\"\\s*:\\s*\"([^\"]+)\"").find(body)?.groupValues?.get(1)
                ?: Regex("\"detail\"\\s*:\\s*\\[\\s*\\{\\s*\"msg\"\\s*:\\s*\"([^\"]+)\"").find(body)?.groupValues?.get(1)
                ?: "خطای سرور (${e.code()})"
            detail
        }
        is UnknownHostException, is ConnectException ->
            "اتصال به سرور برقرار نشد؛ آدرس سرور را در تنظیمات بررسی کنید"
        else -> e.message ?: "خطای نامشخص"
    }
}
