#!/usr/bin/env bb
;; Check whether Paytrail accepts a merchant ID and secret, without creating a payment.
;;
;; Calls GET /merchants/payment-providers signed with the given credentials, the
;; same request kompassi.tickets_v2.providers.paytrail.check_paytrail_credentials
;; makes before saving a new secret. The signature is built the same way as
;; kompassi/tickets_v2/optimized_server/utils/paytrail_hmac.py: the checkout-
;; headers sorted by name as "name:value" lines, then the body (an empty string
;; for GET), joined with newlines.
;;
;; The secret is read from a hidden prompt (or from stdin when not on a
;; terminal), never from the command line, so it stays out of shell history.
;;
;; Usage:
;;   scripts/check-paytrail-credentials.bb --merchant-id 123456
;;   scripts/check-paytrail-credentials.bb --test-merchant
;;   scripts/check-paytrail-credentials.bb --test-merchant --wrong-secret
;;   pass show paytrail/foo | scripts/check-paytrail-credentials.bb -m 123456
;;
;; Exit codes: 0 accepted, 1 refused (401), 2 other error, 64 usage error.

(require '[babashka.cli :as cli]
         '[babashka.http-client :as http]
         '[clojure.string :as str])

(import '[javax.crypto Mac]
        '[javax.crypto.spec SecretKeySpec]
        '[java.time Instant]
        '[java.time.format DateTimeFormatter]
        '[java.time.temporal ChronoUnit]
        '[java.util UUID])

;; Paytrail's public test merchant, also in kompassi's payments META_DEFAULTS.
(def test-merchant-id "375917")
(def test-merchant-secret "SAIPPUAKAUPPIAS")

;; Paytrail has a single API host; test merchants use the same one.
(def default-base-url "https://services.paytrail.com")
(def path "/merchants/payment-providers")

(def spec
  {:merchant-id   {:alias :m :desc "Paytrail merchant ID (checkout-account)"}
   :test-merchant {:alias :t :coerce :boolean
                   :desc (str "Use Paytrail's public test merchant " test-merchant-id
                              " and its published secret; no prompt")}
   :wrong-secret  {:coerce :boolean
                   :desc "With --test-merchant: sign with a deliberately wrong secret, expect 401"}
   :base-url      {:alias :u :default default-base-url
                   :desc "Paytrail API base URL, for a different (test) instance"}
   :timeout       {:coerce :long :default 10 :desc "Request timeout in seconds"}
   :verbose       {:alias :v :coerce :boolean
                   :desc "Print the signed payload, request and response (never the secret)"}
   :help          {:alias :h :coerce :boolean :desc "Show this help"}})

(defn usage []
  (println "Check a Paytrail merchant ID and secret against GET" path)
  (println)
  (println "Usage: check-paytrail-credentials.bb (--merchant-id ID | --test-merchant) [options]")
  (println)
  (println (cli/format-opts {:spec spec
                             :order [:merchant-id :test-merchant :wrong-secret
                                     :base-url :timeout :verbose :help]})))

(defn die [code & msg]
  (binding [*out* *err*] (apply println msg))
  (System/exit code))

(defn hmac-sha256-hex [^String secret ^String payload]
  (let [mac (Mac/getInstance "HmacSHA256")]
    (.init mac (SecretKeySpec. (.getBytes secret "UTF-8") "HmacSHA256"))
    (apply str (map #(format "%02x" (bit-and % 0xff))
                    (.doFinal mac (.getBytes payload "UTF-8"))))))

(defn hmac-payload
  "Sorted checkout-* headers as name:value lines, then the body, joined with \\n."
  [headers body]
  (->> headers
       (filter (fn [[k _]] (str/starts-with? (name k) "checkout-")))
       (sort-by (comp name key))
       (map (fn [[k v]] (str (name k) ":" v)))
       (#(concat % [(or body "")]))
       (str/join "\n")))

(defn timestamp []
  ;; Same shape as kompassi's get_params: ISO-8601, milliseconds, Z.
  (.format DateTimeFormatter/ISO_INSTANT (.truncatedTo (Instant/now) ChronoUnit/MILLIS)))

(defn read-secret []
  (if-let [console (System/console)]
    (let [chars (.readPassword console "Paytrail secret: " (object-array 0))]
      (when chars (String. chars)))
    (read-line)))

(defn -main [args]
  (let [opts (cli/parse-opts args {:spec spec
                                   :error-fn (fn [{:keys [msg]}] (die 64 msg))})
        {:keys [merchant-id test-merchant wrong-secret base-url timeout verbose help]} opts]
    (when help (usage) (System/exit 0))
    (when (and test-merchant merchant-id)
      (die 64 "Give either --merchant-id or --test-merchant, not both."))
    (when (and wrong-secret (not test-merchant))
      (die 64 "--wrong-secret only works with --test-merchant."))
    (when-not (or test-merchant merchant-id)
      (usage) (System/exit 64))
    (let [merchant (if test-merchant test-merchant-id (str merchant-id))
          secret (cond
                   wrong-secret (str test-merchant-secret "X")
                   test-merchant test-merchant-secret
                   :else (str/trim (or (read-secret) "")))
          _ (when (str/blank? secret) (die 64 "Empty secret."))
          url (str (str/replace base-url #"/+$" "") path)
          headers {"checkout-account" merchant
                   "checkout-algorithm" "sha256"
                   "checkout-method" "GET"
                   "checkout-nonce" (str (UUID/randomUUID))
                   "checkout-timestamp" (timestamp)
                   "platform-name" "kompassi"}
          payload (hmac-payload headers "")
          signature (hmac-sha256-hex secret payload)]
      (when verbose
        (println "GET" url)
        (doseq [[k v] (sort headers)] (println (str "  " k ": " v)))
        (println "  signature:" signature)
        (println "Signed payload (between the markers, \\n shown as ⏎):")
        (println (str ">>>" (str/replace payload "\n" "⏎") "<<<")))
      (let [response (try
                       (http/get url {:headers (assoc headers "signature" signature)
                                      :throw false
                                      :timeout (* 1000 timeout)
                                      :client (http/client {:connect-timeout (* 1000 timeout)})})
                       (catch Exception e
                         (die 2 "Could not reach Paytrail:" (.getMessage e))))
            {:keys [status body] response-headers :headers} response]
        (when verbose
          (println "HTTP" status)
          (doseq [[k v] (sort response-headers)] (println (str "  " k ": " v)))
          (println (subs body 0 (min 2000 (count body)))))
        (cond
          (= 200 status)
          (let [expected (hmac-sha256-hex secret (hmac-payload response-headers body))
                received (get response-headers "signature")]
            (cond
              (nil? received)
              (println "ACCEPTED: Paytrail returned 200 for merchant" merchant
                       "(response carried no signature to verify).")
              (= expected received)
              (println "ACCEPTED: Paytrail returned 200 for merchant" merchant
                       "and the response signature verifies with this secret.")
              :else
              (println "ACCEPTED (HTTP 200) for merchant" merchant
                       "but the response signature did NOT verify with this secret."))
            (System/exit 0))

          (= 401 status)
          (die 1 (str "REFUSED: HTTP 401 for merchant " merchant ". Either the secret is wrong, "
                      "or this merchant has no access to " path " (Paytrail uses 401 for both)."
                      (when-not (str/blank? body) (str "\nBody: " body))))

          :else
          (die 2 (str "ERROR: HTTP " status " for merchant " merchant
                      (when-not (str/blank? body) (str "\nBody: " body)))))))))

(-main *command-line-args*)
