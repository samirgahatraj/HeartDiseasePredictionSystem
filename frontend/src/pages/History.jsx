import { useEffect, useState } from "react";
import axios from "axios";


function History(){

    const [history,setHistory] = useState([]);



    useEffect(()=>{


        const fetchHistory = async()=>{


            try{


                const user_id = localStorage.getItem("user_id");


                const response = await axios.get(

                    `http://127.0.0.1:5000/history/${user_id}`

                );


                setHistory(response.data);


            }

            catch(error){

                console.log(error);

            }


        };


        fetchHistory();


    },[]);




    return(

        <div>

            <h1>
                Prediction History
            </h1>


            <table border="1">


                <thead>

                    <tr>

                        <th>Date</th>

                        <th>Age</th>

                        <th>Cholesterol</th>

                        <th>Prediction</th>

                    </tr>

                </thead>



                <tbody>


                {

                history.map((item)=>(


                    <tr key={item.id}>


                        <td>
                            {item.created_at}
                        </td>


                        <td>
                            {item.age}
                        </td>


                        <td>
                            {item.chol}
                        </td>


                        <td>
                            {item.prediction}
                        </td>


                    </tr>


                ))

                }


                </tbody>


            </table>


        </div>

    );


}


export default History;